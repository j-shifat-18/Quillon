from datetime import datetime
from app.graph.state import ReportState
from app.services.github_service import GitHubService
from app.services.llm_service import LLMService
from app.schemas.analysis import ActivityAnalysis

def fetch_activity(state : ReportState):
    print('\n[1] Fetching github activity')

    github = GitHubService()

    try:
        commits = github.fetch_commits(
            start_date=datetime.fromisoformat(
                state["start_date"]
            ),
            end_date=datetime.fromisoformat(
                state["end_date"]
            )
        )
    finally:
        github.close()

    print(f"Found {len(commits)} commits.")

    return {
        "commits": commits
    }

def analyze_changes(state : ReportState):
    print("\n[2] Analyzing code changes...")

    if not state["commits"]:
        print("No commits found!")

        return {
            "analysis" : {
                "changes" : []
            }
        }
    
    llm = LLMService()

    analysis = llm.analyze_changes(state["commits"])

    print(
        f"Identified {len(analysis.changes)} "
        "development changes."
    )

    return {
        "analysis": analysis.model_dump()
    }


def generate_report (state : ReportState):
    print("\n[3] Generating development report...")

    analysis = ActivityAnalysis.model_validate(state["analysis"])

    llm = LLMService()

    report = llm.generate_report(
        project_name=state["repository"].split("/")[-1],
        period=(
            f'{state["start_date"]} '
            f'to {state["end_date"]}'
        ),
        analysis=analysis
    )

    print("Report generated successfully.")

    return {
        "report": report.model_dump()
    }






