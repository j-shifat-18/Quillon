
from typing import Literal

from pydantic import BaseModel, Field


class ChangeAnalysis(BaseModel):

    category: Literal[
        "feature",
        "bug_fix",
        "refactoring",
        "api",
        "database",
        "ui",
        "security",
        "documentation",
        "other"
    ]

    title: str

    description: str

    technical_details: str

    affected_files: list[str]

    related_commits: list[str]

    status: Literal[
        "completed",
        "in_progress",
        "uncertain"
    ]

    confidence: float = Field(
        ge=0,
        le=1
    )


class ActivityAnalysis(BaseModel):

    changes: list[ChangeAnalysis]
