from github import Github, Auth
from datetime import datetime, timezone
from app.config.settings import settings


class GitHubService:

    def __init__(self):

        auth = Auth.Token(settings.github_token)

        self.github = Github(auth=auth)

        self.repo = self.github.get_repo(settings.github_repo)

    def fetch_commits(self, start_date: datetime, end_date: datetime):

        commits = self.repo.get_commits(
            sha=settings.github_branch, since=start_date, until=end_date
        )

        results = []

        for commit in commits:

            commit_data = commit.commit

            author = commit.author.login if commit.author else "Unknown"

            files = []

            for file in commit.files:

                # Ignore generated and sensitive files
                filename = file.filename.lower()

                ignored = [
                    ".env",
                    "package-lock.json",
                    "uv.lock",
                    "poetry.lock",
                    "dist/",
                    "build/",
                    "__pycache__/",
                ]

                if any(item in filename for item in ignored):
                    continue

                files.append(
                    {
                        "filename": file.filename,
                        "status": file.status,
                        "additions": file.additions,
                        "deletions": file.deletions,
                        "patch": (file.patch or "")[:5000],
                    }
                )

            results.append(
                {
                    "sha": commit.sha,
                    "message": commit_data.message,
                    "author": author,
                    "date": (
                        commit_data.author.date.isoformat()
                        if commit_data.author
                        else None
                    ),
                    "url": commit.html_url,
                    "files": files,
                }
            )

        return results

    def fetch_pull_requests(
        self,
        start_date: datetime,
        end_date: datetime
    ):
        if start_date > end_date:
            raise ValueError("start_date must be before end_date")

        print("Fetching pull requests...")

        pull_requests = self.repo.get_pulls(
            state="all",
            sort="updated",
            direction="desc"
        )

        results = []

        for pr in pull_requests:

            # PRs are sorted by updated_at, newest first.
            # Older PRs cannot have been created or updated
            # inside our reporting period.
            if pr.updated_at < start_date:
                break

            activity_dates = [
                pr.created_at,
                pr.updated_at,
                pr.merged_at,
                pr.closed_at
            ]

            # Include PRs with relevant activity in the period.
            relevant = any(
                date is not None
                and start_date <= date <= end_date
                for date in activity_dates
            )

            if not relevant:
                continue

            # Determine current PR status.
            if pr.draft:
                status = "draft"
            elif pr.merged:
                status = "merged"
            elif pr.state == "open":
                status = "open"
            else:
                status = "closed"

            # ---------------------------------
            # Fetch PR commits
            # ---------------------------------

            commits = []

            for commit in pr.get_commits():

                commits.append({
                    "sha": commit.sha,
                    "message": commit.commit.message,
                    "author": (
                        commit.author.login
                        if commit.author
                        else "Unknown"
                    ),
                    "date": (
                        commit.commit.author.date.isoformat()
                        if commit.commit.author
                        and commit.commit.author.date
                        else None
                    )
                })

                # Initial resource limit
                if len(commits) >= 100:
                    break

            # ---------------------------------
            # Fetch changed files and patches
            # ---------------------------------

            files = []

            for file in pr.get_files():

                files.append({
                    "filename": file.filename,
                    "status": file.status,
                    "additions": file.additions,
                    "deletions": file.deletions,
                    "changes": file.changes,
                    "patch": (file.patch or "")[:4000]
                })

                # Initial resource limit
                if len(files) >= 50:
                    break

            # ---------------------------------
            # Fetch reviews
            # ---------------------------------

            reviews = []

            for review in pr.get_reviews():

                reviews.append({
                    "reviewer": (
                        review.user.login
                        if review.user
                        else "Unknown"
                    ),
                    "state": review.state,
                    "submitted_at": (
                        review.submitted_at.isoformat()
                        if review.submitted_at
                        else None
                    ),
                    "body": (review.body or "")[:1000]
                })

                if len(reviews) >= 30:
                    break

            # ---------------------------------
            # Build structured PR data
            # ---------------------------------

            results.append({

                "number": pr.number,

                "title": pr.title,

                "description": (pr.body or "")[:5000],

                "author": (
                    pr.user.login
                    if pr.user
                    else "Unknown"
                ),

                "status": status,

                "merged": pr.merged,

                "created_at": pr.created_at.isoformat(),

                "updated_at": pr.updated_at.isoformat(),

                "merged_at": (
                    pr.merged_at.isoformat()
                    if pr.merged_at
                    else None
                ),

                "closed_at": (
                    pr.closed_at.isoformat()
                    if pr.closed_at
                    else None
                ),

                "base_branch": pr.base.ref,

                "head_branch": pr.head.ref,

                "url": pr.html_url,

                "commits": commits,

                "files": files,

                "reviews": reviews,

                "stats": {
                    "commits": pr.commits,
                    "changed_files": pr.changed_files,
                    "additions": pr.additions,
                    "deletions": pr.deletions
                },

                "commits_truncated": pr.commits > len(commits),

                "files_truncated": pr.changed_files > len(files)

            })

        print(f"Found {len(results)} relevant pull requests.")

        return results

    def close(self):
        self.github.close()
