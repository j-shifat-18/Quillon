
from typing import TypedDict, Any


class ReportState(TypedDict):

    # Input
    repository: str
    start_date: str
    end_date: str

    # GitHub data
    commits: list[dict[str, Any]]
    pull_requests: list[dict[str, Any]]

    # commit analysis
    analysis: dict[str, Any]

    # PR analysis
    pull_request_analysis: dict[str, Any]

    # Final report
    report: dict[str, Any]
