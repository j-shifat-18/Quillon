from datetime import datetime
from typing import Any

from app.graph.state import ReportState
from app.schemas.commit import CommitAnalysisCollection
from app.schemas.pull_request import PullRequestAnalysisCollection
from app.schemas.report import Report
from app.services.github_service import GitHubService
from app.services.llm_service import get_llm_service

# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------

def link_commits_to_pull_requests(
    commits: list[dict[str, Any]],
    pull_requests: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Add a ``pull_requests`` list (PR numbers) to every commit.

    A branch commit belongs to a PR when its SHA is one of the
    PR's commits (merge-commit or rebase merges keep these SHAs)
    or when it is the PR's ``merge_commit_sha`` (the squash /
    merge result on the base branch).
    """

    sha_to_prs: dict[str, list[int]] = {}

    for pr in pull_requests:

        shas = {c["sha"] for c in pr.get("commits", [])}

        if pr.get("merge_commit_sha"):
            shas.add(pr["merge_commit_sha"])

        for sha in shas:
            sha_to_prs.setdefault(sha, []).append(pr["number"])

    return [
        {**commit, "pull_requests": sha_to_prs.get(commit["sha"], [])}
        for commit in commits
    ]


def format_period(start_date: str, end_date: str) -> str:
    start = datetime.fromisoformat(start_date).date().isoformat()
    end = datetime.fromisoformat(end_date).date().isoformat()
    return f"{start} to {end}"


def pull_request_buckets(
    pull_requests: list[dict[str, Any]],
) -> dict[str, list[str]]:
    """
    Sort PRs into merged / open / closed from the real GitHub
    status instead of letting the LLM decide. Drafts count as
    open and are labelled as such.
    """

    buckets = {"merged": [], "open": [], "closed": []}

    for pr in pull_requests:

        label = f'#{pr["number"]} {pr["title"]}'
        status = pr["status"]

        if status == "draft":
            buckets["open"].append(f"{label} (draft)")
        else:
            buckets[status].append(label)

    return buckets


# ---------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------

def fetch_activity(state: ReportState):
    print('\n[1] Fetching github activity')

    github = GitHubService()

    try:
        github.check_rate_limit()

        start_date = datetime.fromisoformat(
            state["start_date"]
        )

        end_date = datetime.fromisoformat(
            state["end_date"]
        )

        default_branch = github.default_branch
        branches = github.get_selected_branches()

        print(f"Branches: {', '.join(branches)} (default: {default_branch})")

        commits = github.fetch_commits(
            start_date=start_date,
            end_date=end_date,
            branches=branches,
        )

        pull_requests = github.fetch_pull_requests(
            start_date=start_date,
            end_date=end_date,
            branches=branches,
        )

    finally:
        github.close()

    commits = link_commits_to_pull_requests(commits, pull_requests)

    linked = sum(1 for c in commits if c["pull_requests"])

    print(f"Found {len(commits)} commits ({linked} belong to a PR).")
    print(f"Found {len(pull_requests)} pull requests.")

    # Build the shared LLM client here, before the two analysis
    # nodes run in parallel, so they never race to create it.
    get_llm_service()

    return {
        "branches": branches,
        "default_branch": default_branch,
        "commits": commits,
        "pull_requests": pull_requests
    }


def analyze_commits(state: ReportState):
    print("\n[2a] Analyzing code changes (parallel)...")

    # Commits that belong to a PR are analysed as part of that
    # PR, so they are left out here to avoid double counting.
    direct_commits = [
        commit for commit in state["commits"]
        if not commit.get("pull_requests")
    ]

    if not direct_commits:
        print("No direct (non-PR) commits found!")

        return {
            "commit_analysis": {
                "changes": []
            }
        }

    commit_analysis = get_llm_service().analyze_commits(
        direct_commits,
        branches=state["branches"],
        default_branch=state["default_branch"],
    )

    print(
        f"Identified {len(commit_analysis.changes)} "
        "development changes."
    )

    return {
        "commit_analysis": commit_analysis.model_dump()
    }


def analyze_pull_requests(state: ReportState):

    print("\n[2b] Analyzing pull requests (parallel)...")

    if not state["pull_requests"]:

        print("No relevant pull requests found.")

        return {
            "pull_request_analysis": {
                "pull_requests": []
            }
        }

    pr_analysis = get_llm_service().analyze_pull_requests(
        state["pull_requests"]
    )

    print(
        "Analyzed pull requests:",
        len(pr_analysis.pull_requests)
    )

    return {
        "pull_request_analysis": pr_analysis.model_dump()
    }


def generate_report(state: ReportState):

    print("\n[3] Generating development report...")

    commit_analysis = CommitAnalysisCollection.model_validate(
        state["commit_analysis"]
    )

    pr_analysis = PullRequestAnalysisCollection.model_validate(
        state["pull_request_analysis"]
    )

    project_name = state["repository"].split("/")[-1]

    period = format_period(state["start_date"], state["end_date"])

    content = get_llm_service().generate_report(
        project_name=project_name,
        period=period,
        commit_analysis=commit_analysis,
        pull_request_analysis=pr_analysis,
        branches=state["branches"],
        default_branch=state["default_branch"],
    )

    buckets = pull_request_buckets(state["pull_requests"])

    report = Report(
        **content.model_dump(),
        project_name=project_name,
        reporting_period=period,
        branches_analyzed=state["branches"],
        pull_requests_merged=buckets["merged"],
        pull_requests_open=buckets["open"],
        pull_requests_closed=buckets["closed"],
    )

    print("Report generated successfully.")

    return {
        "report": report.model_dump()
    }
