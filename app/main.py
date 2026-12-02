
from datetime import UTC, datetime, timedelta

from rich.console import Console
from rich.panel import Panel
from rich.pretty import pprint

from app.config.settings import get_settings
from app.graph.workflow import build_graph

console = Console()


def main():

    console.print(
        Panel(
            "[bold cyan]AI Project Reporting Agent[/bold cyan]",
            subtitle="GitHub Development Analysis"
        )
    )

    settings = get_settings()

    # Reporting period
    end_date = datetime.now(UTC)

    start_date = end_date - timedelta(
        days=settings.report_period_days
    )

    # Build graph
    graph = build_graph()

    # Initial state
    initial_state = {
        "repository": settings.github_repo,

        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),

        "branches": [],
        "default_branch": "",

        "commits": [],
        "pull_requests": [],

        "commit_analysis": {},
        "pull_request_analysis": {},

        "report": {}
    }

    console.print("\n[bold]Starting workflow...[/bold]")

    # Execute
    result = graph.invoke(initial_state)

    # Display report
    console.print("\n[bold green]Report Generated[/bold green]")

    pprint(result["report"])

    console.print(
        Panel(
            "[bold green]Analysis completed successfully![/bold green]",
            title="Workflow Result"
        )
    )


if __name__ == "__main__":
    main()
