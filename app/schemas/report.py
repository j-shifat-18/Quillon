
from pydantic import BaseModel, Field


class ReportContent(BaseModel):
    """
    The part of the report written by the LLM.

    Facts that can be derived directly from the input data
    (project name, period, pull request statuses) are NOT part
    of this schema, so the model cannot get them wrong.
    """

    overview: str

    completed_features: list[str]

    bug_fixes: list[str]

    technical_improvements: list[str]

    work_in_progress: list[str]

    blockers: list[str]

    next_steps: list[str]


class Report(ReportContent):
    """
    Final report = LLM content + deterministic metadata.
    """

    project_name: str

    reporting_period: str

    branches_analyzed: list[str] = Field(default_factory=list)

    pull_requests_merged: list[str] = Field(default_factory=list)

    pull_requests_open: list[str] = Field(default_factory=list)

    pull_requests_closed: list[str] = Field(default_factory=list)
