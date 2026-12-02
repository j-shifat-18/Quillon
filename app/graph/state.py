
from typing import Any, TypedDict


class ReportState(TypedDict):

    # Input
    repository: str
    start_date: str
    end_date: str

    # Branches (resolved from GITHUB_BRANCHES)
    branches: list[str]
    default_branch: str

    # GitHub data
    commits: list[dict[str, Any]]
    pull_requests: list[dict[str, Any]]

    # Commit analysis (direct, non-PR commits)
    commit_analysis: dict[str, Any]

    # PR analysis
    pull_request_analysis: dict[str, Any]

    # Final report
    report: dict[str, Any]
