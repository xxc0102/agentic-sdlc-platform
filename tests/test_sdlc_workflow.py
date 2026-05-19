from __future__ import annotations

import inspect

from app.workflows.sdlc_workflow import ACTIVITY_TIMEOUT, CODEX_ACTIVITY_TIMEOUT, SDLCWorkflow


def test_workflow_type_is_defined():
    assert SDLCWorkflow.__name__ == "SDLCWorkflow"


def test_codex_activity_has_longer_timeout_than_regular_activities():
    assert CODEX_ACTIVITY_TIMEOUT > ACTIVITY_TIMEOUT


def test_codex_activity_timeout_allows_large_project_workers():
    assert CODEX_ACTIVITY_TIMEOUT.total_seconds() >= 4 * 60 * 60


def test_technical_decision_codex_activity_uses_large_project_timeout():
    source = inspect.getsource(SDLCWorkflow.run)

    first_call = source.index('"generate_technical_decisions"')
    status_call = source.index('"status": "technical_review"')
    technical_block = source[first_call:status_call]

    assert 'workflow.patched("technical-decisions-timeout-v1")' in source
    assert "CODEX_ACTIVITY_TIMEOUT" in source
    assert "start_to_close_timeout=technical_decision_timeout" in technical_block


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


def test_workflow_waits_for_resume_signal_when_codex_worker_fails():
    source = inspect.getsource(SDLCWorkflow.run)
    workflow_source = inspect.getsource(SDLCWorkflow)

    failed_branch = source[source.index('implemented.get("worker_failed")') : source.index("run_build_gate")]
    assert "resume_workers" in workflow_source
    assert "_worker_resume_requested" in workflow_source
    assert '"status": "failed"' in failed_branch
    assert "workflow.wait_condition" in failed_branch
    assert "raise RuntimeError" not in failed_branch


def test_workflow_resumes_planned_codex_workers_before_gates():
    source = inspect.getsource(SDLCWorkflow.run)

    failed_branch = source[source.index('implemented.get("worker_failed")') : source.index("run_build_gate")]
    assert '"resume_codex_worker_pipeline"' in failed_branch
    assert failed_branch.index('"resume_codex_worker_pipeline"') < source.index("run_build_gate")


def test_workflow_waits_for_resume_signal_when_gate_fails():
    source = inspect.getsource(SDLCWorkflow.run)
    workflow_source = inspect.getsource(SDLCWorkflow)

    gate_block = source[source.index('"run_build_gate"') : source.index('"generate_deployment_plan"')]
    assert "resume_gates" in workflow_source
    assert "_gate_resume_requested" in workflow_source
    assert "workflow.wait_condition" in gate_block
    assert "run_build_gate" in gate_block
    assert "run_test_gate" in gate_block
    assert "run_review_gate" in gate_block
    assert "run_acceptance_gate" in gate_block
    assert 'raise RuntimeError("Build gate failed")' not in gate_block
    assert 'raise RuntimeError("Test gate failed")' not in gate_block
    assert 'raise RuntimeError("Review gate failed")' not in gate_block
    assert 'raise RuntimeError("Product acceptance gate failed")' not in gate_block


def test_workflow_generates_deployment_plan_and_waits_for_deploy_approval_before_remote_deploy():
    source = inspect.getsource(SDLCWorkflow.run)
    workflow_source = inspect.getsource(SDLCWorkflow)

    assert "generate_deployment_plan" in source
    assert '"status": "deploy_waiting"' in source
    assert "approve_deploy" in workflow_source
    assert "reject_deploy" in workflow_source
    assert source.index("run_review_gate") < source.index("generate_deployment_plan")
    assert source.index("generate_deployment_plan") < source.index("run_deploy_gate")
    assert source.index("run_deploy_gate") < source.index("generate_pr_review_draft")
