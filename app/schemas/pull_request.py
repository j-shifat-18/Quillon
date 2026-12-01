
from typing import Literal

from pydantic import BaseModel, Field


class PullRequestAnalysis(BaseModel):

    number: int

    title: str

    objective: str

    summary: str

    category: Literal[
        "feature",
        "bug_fix",
        "refactoring",
        "api",
        "database",
        "ui",
        "security",
        "documentation",
        "testing",
        "other"
    ]

    status: Literal[
        "draft",
        "open",
        "merged",
        "closed"
    ]

    implementation_details: list[str]

    affected_files: list[str]

    related_commit_shas: list[str]

    review_summary: str

    confidence: float = Field(
        ge=0,
        le=1
    )


class PullRequestAnalysisCollection(BaseModel):

    pull_requests: list[PullRequestAnalysis]
