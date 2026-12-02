from datetime import datetime
from pathlib import PurePosixPath

from github import Auth, Github, GithubRetry

from app.config.settings import get_settings

# ---------------------------------------------------------------
# File filtering
# ---------------------------------------------------------------

# Exact file names that are generated or may contain secrets.
IGNORED_FILENAMES = {
    ".env",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "uv.lock",
    "poetry.lock",
    "pipfile.lock",
    "cargo.lock",
    "go.sum",
}

# Directory names: a file is ignored if ANY path segment matches.
IGNORED_DIRS = {
    "dist",
    "build",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
}

# Binary / minified assets whose diff carries no useful meaning.
IGNORED_SUFFIXES = (
    ".min.js",
    ".min.css",
    ".map",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".ico",
    ".pdf",
    ".zip",
    ".woff",
    ".woff2",
    ".ttf",
)

# Template env files are safe and useful to analyse.
ALLOWED_ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template"}


def is_ignored_file(path: str) -> bool:
    """
    Decide by path *segment* and file name instead of substring,
    so that e.g. ``src/rebuild/x.py`` or ``.env.example`` are not
    dropped by accident while ``.env.local`` still is.
    """

    pure = PurePosixPath(path.lower())
    name = pure.name

    if name in ALLOWED_ENV_TEMPLATES:
        return False

    if name in IGNORED_FILENAMES or name.startswith(".env."):
        return True

    if any(part in IGNORED_DIRS for part in pure.parts[:-1]):
        return True

    return name.endswith(IGNORED_SUFFIXES)


class GitHubService:

    # Warn when fewer core API requests than this remain.
    RATE_LIMIT_WARNING = 200

    def __init__(self):

        self.settings = get_settings()

        auth = Auth.Token(self.settings.github_token)

        self.github = Github(
            auth=auth,
            # 100 items per page = fewer list requests.
            per_page=100,
            # Retries 5xx errors and waits out primary/secondary
            # rate limits (honours Retry-After / reset headers).
            retry=GithubRetry(total=10),
            timeout=30,
        )

        self.repo = self.github.get_repo(self.settings.github_repo)

    def check_rate_limit(self):
        """
        Report remaining API quota before doing expensive work, so
        a near-exhausted token is visible instead of the run
        silently stalling while GithubRetry waits for the reset.
        """

        core = self.github.get_rate_limit().resources.core

        print(
            f"GitHub API quota: {core.remaining}/{core.limit} "
            f"(resets {core.reset.isoformat()})"
        )

        if core.remaining < self.RATE_LIMIT_WARNING:
            print(
                "Warning: GitHub API quota is low; the run may "
                "pause until the limit resets."
            )

        return core.remaining

    @property
    def default_branch(self) -> str:
        return self.repo.default_branch

    def get_branches(self) -> list[str]:
        """Return all branch names in the repository."""

        return [branch.name for branch in self.repo.get_branches()]

    def get_selected_branches(self) -> list[str]:
        """
        Resolve ``GITHUB_BRANCHES`` (comma separated, or ``*`` for
        every branch) into a validated, de-duplicated list.

        The default branch, when selected, always comes first.
        Commits are fetched in this order, so a commit that is on
        the default branch is always tagged with it, even if the
        ``MAX_COMMITS`` cap stops fetching before later branches.
        """

        configured = list(dict.fromkeys(
            branch.strip()
            for branch in self.settings.github_branches.split(",")
            if branch.strip()
        ))

        if not configured:
            raise ValueError("GITHUB_BRANCHES is empty")

        available = self.get_branches()
        default = self.default_branch

        if "*" in configured:
            selected = available
        else:
            available_set = set(available)
            missing = [b for b in configured if b not in available_set]

            if missing:
                raise ValueError(f"Branches not found: {missing}")

            selected = configured

        if default in selected:
            selected = [default] + [b for b in selected if b != default]

        max_branches = self.settings.max_branches

        if len(selected) > max_branches:
            print(
                f"Warning: {len(selected)} branches selected; only the "
                f"first {max_branches} are analysed (MAX_BRANCHES)."
            )
            selected = selected[:max_branches]

        return selected

    def fetch_commits(
        self,
        start_date: datetime,
        end_date: datetime,
        branches: list[str],
    ) -> list[dict]:
        """
        Fetch commits from several branches, each commit only once.

        Every commit gets a ``branches`` list with all analysed
        branches that contain it. A commit already seen on an
        earlier branch is only tagged, so its files are not
        fetched again (that would cost one API request each).

        ``MAX_COMMITS`` limits the number of distinct commits
        across all branches. Branches are processed in the given
        order (default branch first), so the earliest branches
        get priority.
        """

        max_commits = self.settings.max_commits

        by_sha: dict[str, dict] = {}
        skipped = 0

        for branch in branches:

            print(f"Fetching commits from: {branch}")

            commits = self.repo.get_commits(
                sha=branch,
                since=start_date,
                until=end_date,
            )

            for commit in commits:

                known = by_sha.get(commit.sha)

                if known is not None:
                    known["branches"].append(branch)
                    continue

                # The list endpoint does not include changed files,
                # so every new commit costs one extra request. Past
                # the cap, keep scanning (list pages only) so known
                # commits still get every branch tag, but add no
                # new commits.
                if len(by_sha) >= max_commits:
                    skipped += 1
                    continue

                by_sha[commit.sha] = self._build_commit(commit, branch)

        if skipped:
            print(
                f"Warning: {skipped} commit(s) skipped after reaching "
                f"MAX_COMMITS ({max_commits}). They are not analysed."
            )

        return list(by_sha.values())

    def _build_commit(self, commit, branch: str) -> dict:

        commit_data = commit.commit

        author = commit.author.login if commit.author else "Unknown"

        # Merge commits only repeat changes from their parents
        # (already covered by the PR / the merged commits).
        # Skipping their file list saves one request each.
        is_merge = len(commit.parents) > 1

        files = []

        for file in ([] if is_merge else commit.files):

            # Ignore generated and sensitive files
            if is_ignored_file(file.filename):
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

        return {
            "sha": commit.sha,
            "branches": [branch],
            "message": commit_data.message,
            "author": author,
            "date": (
                commit_data.author.date.isoformat()
                if commit_data.author
                else None
            ),
            "url": commit.html_url,
            "is_merge_commit": is_merge,
            "files": files,
        }

    def fetch_pull_requests(
        self,
        start_date: datetime,
        end_date: datetime,
        branches: list[str],
    ):
        """
        Fetch PRs with activity in the period whose base (target)
        or head (source) branch is one of ``branches``.
        """

        if start_date > end_date:
            raise ValueError("start_date must be before end_date")

        print("Fetching pull requests...")

        pull_requests = self.repo.get_pulls(
            state="all",
            sort="updated",
            direction="desc"
        )

        selected = set(branches)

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

            # Only PRs that touch an analysed branch. Checked
            # before the expensive per-PR requests below.
            if (
                pr.base.ref not in selected
                and pr.head.ref not in selected
            ):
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
            ignored_files = 0

            for file in pr.get_files():

                if is_ignored_file(file.filename):
                    ignored_files += 1
                    continue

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

                # SHA of the merge / squash / rebase result on the
                # base branch; used to link branch commits to PRs.
                "merge_commit_sha": (
                    pr.merge_commit_sha if pr.merged else None
                ),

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

                # Deliberately ignored files are not "missing".
                "files_truncated": (
                    pr.changed_files > len(files) + ignored_files
                ),

                "ignored_files": ignored_files

            })

        print(f"Found {len(results)} relevant pull requests.")

        return results

    def close(self):
        self.github.close()
