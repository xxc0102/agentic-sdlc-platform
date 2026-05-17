from __future__ import annotations

import importlib

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.session import get_engine, init_db, reset_engine_for_tests


def _configure(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("START_TEMPORAL_WORKFLOWS", "false")
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    reset_settings_cache()
    reset_engine_for_tests()
    init_db()


def _load_modules():
    import app.api.approvals as approvals_module
    import app.api.auth as auth_module
    import app.api.runs as runs_module

    importlib.reload(auth_module)
    importlib.reload(approvals_module)
    importlib.reload(runs_module)
    return runs_module, approvals_module, auth_module


@pytest.mark.asyncio
async def test_create_and_get_run(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    runs_module, _approvals_module, _auth_module = _load_modules()

    with Session(get_engine(), expire_on_commit=False) as db:
        created = await runs_module.create_run(
            runs_module.RunCreateRequest(
                requirement="Build a todo API",
                project_path=str(tmp_path / "target"),
            ),
            db,
        )
        fetched = await runs_module.get_run(created.run_id, db)

    assert fetched["id"] == created.run_id
    assert fetched["status"] == "intake"


@pytest.mark.asyncio
async def test_approve_technical_endpoint_updates_run_status(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    runs_module, approvals_module, _auth_module = _load_modules()

    with Session(get_engine(), expire_on_commit=False) as db:
        created = await runs_module.create_run(
            runs_module.RunCreateRequest(
                requirement="Build a CRM",
                project_path=str(tmp_path / "target"),
            ),
            db,
        )
        approved = await approvals_module.approve_technical(
            created.run_id,
            approvals_module.ApprovalRequest(feedback="技术方案确认。"),
            db,
        )

    with Session(get_engine(), expire_on_commit=False) as db:
        fetched = await runs_module.get_run(created.run_id, db)

    assert approved["status"] == "technical_approval_sent"
    assert fetched["status"] == "technical_approved"


@pytest.mark.asyncio
async def test_create_run_rejects_project_path_outside_allowlist(monkeypatch, tmp_path):
    monkeypatch.setenv("PROJECT_PATH_ALLOWLIST", str(tmp_path / "allowed"))
    _configure(monkeypatch, tmp_path)
    runs_module, _approvals_module, _auth_module = _load_modules()

    with Session(get_engine(), expire_on_commit=False) as db:
        with pytest.raises(HTTPException) as exc_info:
            await runs_module.create_run(
                runs_module.RunCreateRequest(
                    requirement="Build a todo API",
                    project_path=str(tmp_path / "outside"),
                ),
                db,
            )

    assert exc_info.value.status_code == 400
    assert "project_path" in str(exc_info.value.detail)


def test_api_routes_require_bearer_token_when_configured(monkeypatch, tmp_path):
    monkeypatch.setenv("API_BEARER_TOKEN", "secret-token")
    _configure(monkeypatch, tmp_path)
    runs_module, approvals_module, auth_module = _load_modules()

    run_paths = {
        route.path
        for route in runs_module.router.routes
        if any(dep.call is auth_module.require_api_access for dep in route.dependant.dependencies)
    }
    approval_paths = {
        route.path
        for route in approvals_module.router.routes
        if any(dep.call is auth_module.require_api_access for dep in route.dependant.dependencies)
    }

    assert "/api/runs" in run_paths
    assert "/api/runs/{run_id}" in run_paths
    assert "/api/runs/{run_id}/summary" in run_paths
    assert "/api/runs/{run_id}/approve-technical" in approval_paths


@pytest.mark.asyncio
async def test_run_summary_exposes_trace_context(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    runs_module, _approvals_module, _auth_module = _load_modules()

    with Session(get_engine(), expire_on_commit=False) as db:
        created = await runs_module.create_run(
            runs_module.RunCreateRequest(
                requirement="Build a todo API",
                project_path=str(tmp_path / "target"),
            ),
            db,
        )
        summary = await runs_module.get_run_summary(created.run_id, db)

    trace = summary["trace"]
    assert trace["run_id"] == created.run_id
    assert trace["temporal_workflow_id"] == f"sdlc-{created.run_id}"
    assert trace["status"] == "intake"
