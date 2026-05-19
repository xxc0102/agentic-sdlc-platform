from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.models import Base


_engine: Engine | None = None
SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False)


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        settings = get_settings()
        connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
        _engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)
        SessionLocal.configure(bind=_engine)
    return _engine


def init_db() -> None:
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    _migrate_legacy_sqlite_schema(engine)


def _sqlite_columns(engine: Engine, table_name: str) -> set[str]:
    with engine.connect() as connection:
        rows = connection.exec_driver_sql(f"PRAGMA table_info({table_name})").all()
    return {str(row[1]) for row in rows}


def _migrate_legacy_sqlite_schema(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    workflow_run_columns = _sqlite_columns(engine, "workflow_runs")
    gate_result_columns = _sqlite_columns(engine, "gate_results")
    artifact_columns = _sqlite_columns(engine, "artifacts")

    with engine.begin() as connection:
        if "approval_status" not in workflow_run_columns:
            connection.exec_driver_sql(
                "ALTER TABLE workflow_runs "
                "ADD COLUMN approval_status VARCHAR(64) NOT NULL DEFAULT 'not_requested'"
            )
            connection.exec_driver_sql(
                """
                UPDATE workflow_runs
                SET approval_status = CASE status
                    WHEN 'technical_review' THEN 'technical_pending'
                    WHEN 'technical_approved' THEN 'technical_approved'
                    WHEN 'technical_rejected' THEN 'technical_rejected'
                    WHEN 'spec_waiting' THEN 'spec_pending'
                    WHEN 'spec_rejected' THEN 'spec_rejected'
                    WHEN 'approved' THEN 'spec_approved'
                    WHEN 'planning' THEN 'spec_approved'
                    WHEN 'worker_planning' THEN 'spec_approved'
                    WHEN 'worker_executing' THEN 'spec_approved'
                    WHEN 'implementing' THEN 'spec_approved'
                    WHEN 'building' THEN 'spec_approved'
                    WHEN 'testing' THEN 'spec_approved'
                    WHEN 'reviewing' THEN 'spec_approved'
                    WHEN 'deploy_waiting' THEN 'deploy_pending'
                    WHEN 'deploy_approved' THEN 'deploy_approved'
                    WHEN 'deploy_rejected' THEN 'deploy_rejected'
                    WHEN 'deploying' THEN 'spec_approved'
                    WHEN 'reporting' THEN 'spec_approved'
                    WHEN 'completed' THEN 'spec_approved'
                    WHEN 'failed' THEN 'spec_approved'
                    WHEN 'cancelled' THEN 'cancelled'
                    ELSE 'not_requested'
                END
                """
            )
        if "status" not in gate_result_columns:
            connection.exec_driver_sql(
                "ALTER TABLE gate_results "
                "ADD COLUMN status VARCHAR(64) NOT NULL DEFAULT 'pending'"
            )
            connection.exec_driver_sql(
                """
                UPDATE gate_results
                SET status = CASE
                    WHEN passed = 1 THEN 'passed'
                    WHEN passed = 0 THEN 'failed'
                    ELSE 'pending'
                END
                """
            )
        if "metadata_json" not in artifact_columns:
            connection.exec_driver_sql(
                "ALTER TABLE artifacts ADD COLUMN metadata_json JSON NOT NULL DEFAULT '{}'"
            )

        connection.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_workflow_runs_approval_status_updated_at "
            "ON workflow_runs (approval_status, updated_at)"
        )
        connection.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_gate_results_status_created_at "
            "ON gate_results (status, created_at)"
        )


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal(bind=get_engine())
    try:
        yield session
    finally:
        session.close()


def reset_engine_for_tests() -> None:
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = None
    SessionLocal.configure(bind=None)
