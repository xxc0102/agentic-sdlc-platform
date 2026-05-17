from __future__ import annotations

from typing import TypedDict


class SDLCState(TypedDict, total=False):
    run_id: str
    requirement: str
    spec_path: str | None
    plan_path: str | None
    worktree_path: str | None
    build_passed: bool
    test_passed: bool
    review_passed: bool
    deploy_passed: bool
    failure_reason: str | None
    retry_count: int
    max_retries: int
    next_node: str

