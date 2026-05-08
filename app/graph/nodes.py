from __future__ import annotations

from app.graph.state import SDLCState


def route_after_gate(state: SDLCState) -> str:
    if not state.get("build_passed", False):
        return "implementation"
    if not state.get("test_passed", False):
        return "implementation"
    if not state.get("review_passed", False):
        return "implementation"
    if not state.get("deploy_passed", False):
        retry_count = state.get("retry_count", 0)
        max_retries = state.get("max_retries", 2)
        return "deploy_gate" if retry_count < max_retries else "failed"
    return "acceptance_report"


def complete_acceptance_report(state: SDLCState) -> SDLCState:
    return {**state, "next_node": "archive"}


def mark_failed(state: SDLCState) -> SDLCState:
    return {**state, "next_node": "failed"}

