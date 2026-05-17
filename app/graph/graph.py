from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.graph.nodes import complete_acceptance_report, mark_failed, route_after_gate
from app.graph.state import SDLCState


def _pass_through(node_name: str):
    def node(state: SDLCState) -> SDLCState:
        return {**state, "next_node": node_name}

    return node


def build_sdlc_graph():
    graph = StateGraph(SDLCState)
    for node_name in [
        "intake",
        "spec_generation",
        "plan_generation",
        "prepare_worktree",
        "implementation",
        "build_gate",
        "test_gate",
        "review_gate",
        "deploy_gate",
    ]:
        graph.add_node(node_name, _pass_through(node_name))
    graph.add_node("acceptance_report", complete_acceptance_report)
    graph.add_node("archive", _pass_through("archive"))
    graph.add_node("failed", mark_failed)

    graph.set_entry_point("intake")
    graph.add_edge("intake", "spec_generation")
    graph.add_edge("spec_generation", "plan_generation")
    graph.add_edge("plan_generation", "prepare_worktree")
    graph.add_edge("prepare_worktree", "implementation")
    graph.add_edge("implementation", "build_gate")
    graph.add_edge("build_gate", "test_gate")
    graph.add_edge("test_gate", "review_gate")
    graph.add_edge("review_gate", "deploy_gate")
    graph.add_conditional_edges(
        "deploy_gate",
        route_after_gate,
        {
            "implementation": "implementation",
            "deploy_gate": "deploy_gate",
            "failed": "failed",
            "acceptance_report": "acceptance_report",
        },
    )
    graph.add_edge("acceptance_report", "archive")
    graph.add_edge("archive", END)
    graph.add_edge("failed", END)
    return graph.compile()

