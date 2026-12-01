from langgraph.graph import StateGraph, START, END
from app.graph.state import ReportState
from app.graph.nodes import (
    fetch_activity,
    analyze_changes,
    analyze_pull_requests,
    generate_report
)

def build_graph():
    builder = StateGraph(ReportState)

    # create nodes

    builder.add_node(
        "fetch_activity" , fetch_activity
    )

    builder.add_node(
        "analyze_changes" , analyze_changes
    )

    builder.add_node(
        "analyze_pull_requests",
        analyze_pull_requests
    )

    builder.add_node(
        "generate_report" , generate_report
    )

    # execution workflow

    builder.add_edge(
        START , "fetch_activity"
    )

    builder.add_edge(
        "fetch_activity",
        "analyze_changes"
    )

    builder.add_edge(
        "analyze_changes",
        "analyze_pull_requests"
    )

    builder.add_edge(
        "analyze_pull_requests",
        "generate_report"
    )

    builder.add_edge(
        "generate_report",
        END
    )

    return builder.compile()


