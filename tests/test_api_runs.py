from __future__ import annotations

import importlib

from fastapi.testclient import TestClient

from app.core.config import reset_settings_cache
from app.db.session import reset_engine_for_tests


def test_create_and_get_run(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("START_TEMPORAL_WORKFLOWS", "false")
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    reset_settings_cache()
    reset_engine_for_tests()

    import app.main as main_module

    importlib.reload(main_module)
    with TestClient(main_module.app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200

        created = client.post(
            "/api/runs",
            json={"requirement": "Build a todo API", "project_path": str(tmp_path / "target")},
        )
        assert created.status_code == 200
        run_id = created.json()["run_id"]

        fetched = client.get(f"/api/runs/{run_id}")
        assert fetched.status_code == 200
        assert fetched.json()["status"] == "intake"

