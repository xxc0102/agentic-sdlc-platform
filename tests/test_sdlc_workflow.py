from __future__ import annotations

import inspect

from app.workflows.sdlc_workflow import ACTIVITY_TIMEOUT, CODEX_ACTIVITY_TIMEOUT, SDLCWorkflow


def test_workflow_type_is_defined():
    assert SDLCWorkflow.__name__ == "SDLCWorkflow"


def test_codex_activity_has_longer_timeout_than_regular_activities():
    assert CODEX_ACTIVITY_TIMEOUT > ACTIVITY_TIMEOUT


def test_workflow_records_failed_status_before_reraising_activity_failure():
    source = inspect.getsource(SDLCWorkflow.run)

    assert '"status": "failed"' in source
    assert "mark_run_status" in source
    assert "raise" in source


def test_workflow_waits_for_technical_approval_before_spec_generation():
    source = inspect.getsource(SDLCWorkflow.run)

    assert "generate_technical_decisions" in source
    assert '"status": "technical_review"' in source
    assert "approve_technical" in inspect.getsource(SDLCWorkflow)
    assert source.index("generate_technical_decisions") < source.index("generate_spec")


def test_workflow_generates_worker_plan_after_plan_and_before_worktree():
    source = inspect.getsource(SDLCWorkflow.run)

    assert "generate_worker_plan" in source
    assert source.index("generate_plan") < source.index("generate_worker_plan")
    assert source.index("generate_worker_plan") < source.index("prepare_worktree")


def test_workflow_executes_each_codex_worker_as_temporal_activity_before_gates():
    source = inspect.getsource(SDLCWorkflow.run)

    assert "run_codex_worker_task" in source
    assert "finalize_codex_worker_tasks" in source
    assert "asyncio.gather" in source
    assert source.index("prepare_worktree") < source.index("run_codex_worker_task")
    assert source.index("finalize_codex_worker_tasks") < source.index("run_build_gate")
