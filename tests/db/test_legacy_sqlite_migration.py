from __future__ import annotations

import sqlite3
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.models import Artifact, GateResult, WorkflowRun
from app.db.session import get_engine, init_db, reset_engine_for_tests


def _create_legacy_database(path: Path) -> None:
    with sqlite3.connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE workflow_runs (
                id VARCHAR(36) PRIMARY KEY,
                temporal_workflow_id VARCHAR(128) NOT NULL UNIQUE,
                requirement TEXT NOT NULL,
                status VARCHAR(64) NOT NULL,
                repo_url TEXT,
                project_path TEXT,
                worktree_path TEXT,
                branch_name TEXT,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE gate_results (
                id VARCHAR(36) PRIMARY KEY,
                run_id VARCHAR(36) NOT NULL,
                gate_name VARCHAR(128) NOT NULL,
                command TEXT,
                exit_code INTEGER,
                log_path TEXT,
                passed BOOLEAN NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE artifacts (
                id VARCHAR(36) PRIMARY KEY,
                run_id VARCHAR(36) NOT NULL,
                kind VARCHAR(64) NOT NULL,
                path TEXT NOT NULL,
                sha256 VARCHAR(64) NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            INSERT INTO workflow_runs (
                id, temporal_workflow_id, requirement, status
            ) VALUES (
                '11111111-1111-1111-1111-111111111111',
                'sdlc-11111111-1111-1111-1111-111111111111',
                'legacy run',
                'spec_waiting'
            );

            INSERT INTO gate_results (
                id, run_id, gate_name, passed
            ) VALUES (
                'gate-1',
                '11111111-1111-1111-1111-111111111111',
                'test',
                1
            );

            INSERT INTO artifacts (
                id, run_id, kind, path, sha256
            ) VALUES (
                'artifact-1',
                '11111111-1111-1111-1111-111111111111',
                'spec',
                '/tmp/spec.md',
                'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
            );
            """
        )


def test_init_db_migrates_legacy_sqlite_runtime_schema(monkeypatch, tmp_path):
    db_path = tmp_path / "legacy.db"
    _create_legacy_database(db_path)
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{db_path}")
    reset_settings_cache()
    reset_engine_for_tests()

    init_db()

    with sqlite3.connect(db_path) as connection:
        columns = {
            table: {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
            for table in ("workflow_runs", "gate_results", "artifacts")
        }
    assert "approval_status" in columns["workflow_runs"]
    assert "status" in columns["gate_results"]
    assert "metadata_json" in columns["artifacts"]

    with Session(get_engine()) as session:
        run = session.get(WorkflowRun, "11111111-1111-1111-1111-111111111111")
        gate = session.get(GateResult, "gate-1")
        artifact = session.get(Artifact, "artifact-1")

    assert run is not None
    assert run.approval_status == "spec_pending"
    assert gate is not None
    assert gate.status == "passed"
    assert artifact is not None
    assert artifact.metadata_json == {}
