from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.db.models import Artifact, Base, CodexCall, CodexWorkerTask, GateResult, WorkflowRun
from app.db.schema import ApprovalStatus, GateStatus, RunStatus, WorkerStatus


def _session(tmp_path: Path) -> Session:
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'schema.db'}")
    Base.metadata.create_all(engine)
    return Session(engine, expire_on_commit=False)


def test_workflow_run_auto_syncs_approval_status_and_normalizes_ids(tmp_path):
    session = _session(tmp_path)
    run_id = "11111111-1111-1111-1111-111111111111"

    run = WorkflowRun(
        id=run_id,
        temporal_workflow_id=f"  sdlc-{run_id}  ",
        requirement="Ship the approved platform changes",
        status=RunStatus.SPEC_WAITING,
    )

    session.add(run)
    session.commit()
    session.refresh(run)

    assert run.temporal_workflow_id == f"sdlc-{run_id}"
    assert run.approval_status == ApprovalStatus.SPEC_PENDING

    run.status = RunStatus.APPROVED
    session.commit()
    session.refresh(run)

    assert run.approval_status == ApprovalStatus.SPEC_APPROVED


def test_terminal_run_status_preserves_existing_approval_progress(tmp_path):
    session = _session(tmp_path)
    run_id = "12121212-1212-1212-1212-121212121212"

    run = WorkflowRun(
        id=run_id,
        temporal_workflow_id=f"sdlc-{run_id}",
        requirement="Do not lose approval phase on terminal status",
        status=RunStatus.SPEC_WAITING,
    )

    session.add(run)
    session.commit()
    session.refresh(run)

    assert run.approval_status == ApprovalStatus.SPEC_PENDING

    run.status = RunStatus.FAILED
    session.commit()
    session.refresh(run)

    assert run.approval_status == ApprovalStatus.SPEC_PENDING


def test_invalid_status_values_are_rejected(tmp_path):
    session = _session(tmp_path)
    run_id = "22222222-2222-2222-2222-222222222222"

    session.add(
        WorkflowRun(
            id=run_id,
            temporal_workflow_id=f"sdlc-{run_id}",
            requirement="Validate the schema contract",
            status="not_a_real_status",
        )
    )

    with pytest.raises((ValueError, StatementError, IntegrityError)):
        session.commit()


def test_gate_status_and_thread_ids_are_normalized(tmp_path):
    session = _session(tmp_path)
    run_id = "33333333-3333-3333-3333-333333333333"
    run = WorkflowRun(
        id=run_id,
        temporal_workflow_id=f"sdlc-{run_id}",
        requirement="Track worker and gate state cleanly",
        status=RunStatus.IMPLEMENTING,
    )
    session.add(run)
    session.commit()

    task = CodexWorkerTask(
        id="worker-1",
        run_id=run_id,
        sequence=1,
        role="data_worker",
        stage="implementation",
        status=WorkerStatus.RUNNING,
        objective="Unify state persistence",
        allowed_paths_json=["app/db/**"],
        depends_on_json=[],
        thread_id="  worker-thread-1  ",
    )
    call = CodexCall(
        id="codex-1",
        run_id=run_id,
        step_id=None,
        mode="worker_exec",
        prompt_path=None,
        cwd=str(tmp_path),
        model="gpt-5.4",
        sandbox="workspace-write",
        exit_code=0,
        thread_id="  call-thread-1  ",
        output_path=str(tmp_path / "output.md"),
        changed_files_json=[],
    )
    gate = GateResult(
        id="gate-1",
        run_id=run_id,
        gate_name="test",
        command="pytest",
        exit_code=0,
        log_path=str(tmp_path / "gate.log"),
        passed=True,
    )

    session.add_all([task, call, gate])
    session.commit()
    session.refresh(task)
    session.refresh(call)
    session.refresh(gate)

    assert task.thread_id == "worker-thread-1"
    assert call.thread_id == "call-thread-1"
    assert gate.status == GateStatus.PASSED

    gate.status = GateStatus.FAILED
    session.commit()
    session.refresh(gate)

    assert gate.passed is False


def test_artifact_metadata_and_indexes_are_created(tmp_path):
    session = _session(tmp_path)
    run_id = "44444444-4444-4444-4444-444444444444"
    run = WorkflowRun(
        id=run_id,
        temporal_workflow_id=f"sdlc-{run_id}",
        requirement="Persist artifact metadata",
        status=RunStatus.PLANNING,
    )
    session.add(run)
    session.commit()

    artifact_path = tmp_path / "artifacts" / run_id / "spec.md"
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_text("# Spec\n", encoding="utf-8")
    artifact = Artifact(
        id="artifact-1",
        run_id=run_id,
        kind="spec",
        path=str(artifact_path),
        sha256=hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
    )
    session.add(artifact)
    session.commit()
    session.refresh(artifact)

    assert artifact.metadata_json["filename"] == "spec.md"
    assert artifact.metadata_json["suffix"] == ".md"
    assert artifact.metadata_json["bytes"] == artifact_path.stat().st_size

    index_names = {
        name
        for table in ("workflow_runs", "codex_calls", "codex_worker_tasks", "gate_results", "artifacts")
        for name in {item["name"] for item in inspect(session.bind).get_indexes(table)}
    }
    assert {
        "ix_workflow_runs_status_created_at",
        "ix_codex_calls_thread_id_created_at",
        "ix_codex_worker_tasks_run_sequence",
        "ix_gate_results_run_gate_created_at",
        "ix_artifacts_run_kind_created_at",
    } <= index_names
