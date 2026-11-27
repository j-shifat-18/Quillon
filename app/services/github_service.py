
from github import Github, Auth
from datetime import datetime, timezone
from app.config.settings import settings


class GitHubService:

    def __init__(self):

        auth = Auth.Token(settings.github_token)

        self.github = Github(auth=auth)

        self.repo = self.github.get_repo(
            settings.github_repo
        )

    def fetch_commits(
        self,
        start_date: datetime,
        end_date: datetime
    ):

        commits = self.repo.get_commits(
            sha=settings.github_branch,
            since=start_date,
            until=end_date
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
                    "__pycache__/"
                ]

                if any(item in filename for item in ignored):
                    continue

                files.append({
                    "filename": file.filename,
                    "status": file.status,
                    "additions": file.additions,
                    "deletions": file.deletions,
                    "patch": (file.patch or "")[:5000]
                })

            results.append({

                "sha": commit.sha,

                "message": commit_data.message,

                "author": author,

                "date": (
                    commit_data.author.date.isoformat()
                    if commit_data.author
                    else None
                ),

                "url": commit.html_url,

                "files": files

            })

        return results

    def close(self):
        self.github.close()
