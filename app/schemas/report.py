
from pydantic import BaseModel


class Report(BaseModel):

    project_name: str

    reporting_period: str

    overview: str

    completed_features: list[str]

    bug_fixes: list[str]

    technical_improvements: list[str]

    work_in_progress: list[str]

    blockers: list[str]

    next_steps: list[str]
