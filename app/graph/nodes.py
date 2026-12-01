from datetime import datetime
from app.graph.state import ReportState
from app.services.github_service import GitHubService
from app.services.llm_service import LLMService
from app.schemas.analysis import ActivityAnalysis
from app.schemas.pull_request import PullRequestAnalysisCollection

def fetch_activity(state : ReportState):
    print('\n[1] Fetching github activity')

    github = GitHubService()

    try:
        start_date = datetime.fromisoformat(
            state["start_date"]
        )

        end_date = datetime.fromisoformat(
            state["end_date"]
        )

        commits = github.fetch_commits(
            start_date=start_date,
            end_date=end_date
        )

        pull_requests = github.fetch_pull_requests(
            start_date=start_date,
            end_date=end_date
        )

    finally:
        github.close()

    print(f"Found {len(commits)} commits.\n")  
    print(f"Found {len(pull_requests)} pull requests.")

    return {
        "commits": commits,
        "pull_requests": pull_requests
    }


def analyze_pull_requests(state: ReportState):

    print("\n[3] Analyzing pull requests...")

    if not state["pull_requests"]:

        print("No relevant pull requests found.")

        return {
            "pull_request_analysis": {
                "pull_requests": []
            }
        }

    llm = LLMService()

    analysis = llm.analyze_pull_requests(
        state["pull_requests"]
    )

    print(
        "Analyzed pull requests:",
        len(analysis.pull_requests)
    )

    return {
        "pull_request_analysis": analysis.model_dump()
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


def generate_report(state: ReportState):

    print("\n[4] Generating development report...")

    analysis = ActivityAnalysis.model_validate(
        state["analysis"]
    )

    pr_analysis = PullRequestAnalysisCollection.model_validate(
        state["pull_request_analysis"]
    )

    llm = LLMService()

    report = llm.generate_report(
        project_name=state["repository"].split("/")[-1],
        period=(
            f'{state["start_date"]} '
            f'to {state["end_date"]}'
        ),
        analysis=analysis,
        pull_request_analysis=pr_analysis
    )

    print("Report generated successfully.")

    return {
        "report": report.model_dump()
    }






