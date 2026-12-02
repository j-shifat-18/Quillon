from langgraph.graph import END, START, StateGraph

from app.graph.nodes import (
    analyze_changes,
    analyze_pull_requests,
    fetch_activity,
    generate_report,
)
from app.graph.state import ReportState


def build_graph():
    builder = StateGraph(ReportState)

    # create nodes

    builder.add_node("fetch_activity", fetch_activity)

    builder.add_node("analyze_changes", analyze_changes)

    builder.add_node("analyze_pull_requests", analyze_pull_requests)

    builder.add_node("generate_report", generate_report)

    # execution workflow

    builder.add_edge(START, "fetch_activity")

    # Parallel execution
    builder.add_edge("fetch_activity", "analyze_changes")
    builder.add_edge("fetch_activity", "analyze_pull_requests")

    # Join: generate_report receives both analysis results  
    builder.add_edge("analyze_changes", "generate_report")
    builder.add_edge("analyze_pull_requests", "generate_report")

    builder.add_edge("generate_report", END)

    return builder.compile()
