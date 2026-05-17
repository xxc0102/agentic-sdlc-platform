from __future__ import annotations

import asyncio
import importlib
import inspect
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.models import Base, WorkflowRun
from app.db.session import get_engine, reset_engine_for_tests


def _await(value):
    if inspect.isawaitable(value):
        return asyncio.run(value)
    return value


def _configure_app(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("START_TEMPORAL_WORKFLOWS", "false")
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("CODEX_MODE", "exec")
    monkeypatch.setenv("CODEX_MODEL", "gpt-5.4")
    monkeypatch.setenv("CODEX_DRY_RUN", "true")
    monkeypatch.setenv("CODEX_SESSION_MODE", "fresh")
    reset_settings_cache()
    reset_engine_for_tests()

    import app.api.approvals as approvals_module
    import app.api.artifacts as artifacts_module
    import app.api.runs as runs_module
    import app.main as main_module

    importlib.reload(runs_module)
    importlib.reload(approvals_module)
    importlib.reload(artifacts_module)
    importlib.reload(main_module)

    Base.metadata.create_all(bind=get_engine())
    return main_module, runs_module, approvals_module, artifacts_module


def test_console_run_flow_smoke(monkeypatch, tmp_path):
    main_module, runs_module, approvals_module, artifacts_module = _configure_app(monkeypatch, tmp_path)

    console_route = next(route for route in main_module.app.routes if getattr(route, "path", None) == "/console")
    console_response = _await(console_route.endpoint())
    console_html = Path(console_response.path).read_text(encoding="utf-8")

    with Session(get_engine()) as db:
        created = _await(runs_module.create_run(runs_module.RunCreateRequest(requirement="Integration smoke"), db))
        run_id = created.run_id

        recent = _await(runs_module.list_runs(db=db))
        intake_summary = _await(runs_module.get_run_summary(run_id, db))
        approve_technical = _await(
            approvals_module.approve_technical(run_id, approvals_module.ApprovalRequest(approved=True), db)
        )
        db.expire_all()
        after_technical = db.get(WorkflowRun, run_id)
        after_technical_status = after_technical.status
        after_technical_approval_status = after_technical.approval_status
        approve_spec = _await(
            approvals_module.approve_spec(run_id, approvals_module.ApprovalRequest(approved=True), db)
        )
        db.expire_all()
        after_spec = db.get(WorkflowRun, run_id)
        after_spec_status = after_spec.status
        after_spec_approval_status = after_spec.approval_status
        approved_summary = _await(runs_module.get_run_summary(run_id, db))
        artifacts = _await(artifacts_module.list_artifacts(run_id, db))

    assert console_response.media_type == "text/html"
    assert "/api/runs" in console_html
    assert 'id="refresh-current-run"' in console_html

    assert recent["runs"][0]["id"] == run_id
    assert recent["runs"][0]["status"] == "intake"
    assert intake_summary["run"]["requirement"] == "Integration smoke"
    assert intake_summary["status_label"] == "已接收"
    assert intake_summary["trace"]["run_id"] == run_id
    assert intake_summary["trace"]["temporal_workflow_id"] == f"sdlc-{run_id}"
    assert intake_summary["runtime"]["codex_session_mode"] == "fresh"

    assert approve_technical == {"status": "technical_approval_sent"}
    assert after_technical_status == "technical_approved"
    assert after_technical_approval_status == "technical_approved"

    assert approve_spec == {"status": "approval_sent"}
    assert after_spec_status == "approved"
    assert after_spec_approval_status == "spec_approved"
    assert approved_summary["run"]["status"] == "approved"
    assert approved_summary["status_label"] == "已批准"
    assert approved_summary["trace"]["status"] == "approved"
    assert artifacts == []
