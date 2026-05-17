from __future__ import annotations

import sqlite3

from app.chainlit_persistence import (
    build_chainlit_database_url,
    describe_chainlit_storage_boundary,
    get_chainlit_login,
    init_chainlit_history_database,
)


def test_init_chainlit_history_database_creates_required_tables(tmp_path):
    db_path = tmp_path / "chainlit-history.db"

    init_chainlit_history_database(db_path)

    with sqlite3.connect(db_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        step_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(steps)").fetchall()
        }

    assert {"users", "threads", "steps", "elements", "feedbacks"} <= tables
    assert {
        "id",
        "threadId",
        "type",
        "input",
        "output",
        "command",
        "modes",
        "defaultOpen",
        "autoCollapse",
    } <= step_columns


def test_chainlit_database_url_uses_independent_sqlite_file(tmp_path, monkeypatch):
    db_path = tmp_path / "history.db"
    monkeypatch.setenv("CHAINLIT_HISTORY_DB_PATH", str(db_path))

    assert build_chainlit_database_url() == f"sqlite+aiosqlite:///{db_path}"


def test_chainlit_login_defaults_are_local_only(monkeypatch):
    monkeypatch.delenv("CHAINLIT_LOCAL_USERNAME", raising=False)
    monkeypatch.delenv("CHAINLIT_LOCAL_PASSWORD", raising=False)

    login = get_chainlit_login()

    assert login.username == "admin"
    assert login.password == "agentic-local"


def test_chainlit_history_database_creates_history_indexes(tmp_path):
    db_path = tmp_path / "chainlit-history.db"

    init_chainlit_history_database(db_path)

    with sqlite3.connect(db_path) as connection:
        indexes = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            ).fetchall()
        }

    assert {
        "idx_chainlit_threads_userIdentifier_createdAt",
        "idx_chainlit_steps_threadId_createdAt",
        "idx_chainlit_elements_threadId_forId",
        "idx_chainlit_feedbacks_threadId_forId",
    } <= indexes


def test_chainlit_storage_boundary_keeps_history_outside_platform_database(tmp_path, monkeypatch):
    history_path = tmp_path / "chainlit-history.db"
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://agentic_sdlc:agentic_sdlc@127.0.0.1:55432/agentic_sdlc",
    )
    monkeypatch.setenv("CHAINLIT_HISTORY_DB_PATH", str(history_path))

    boundary = describe_chainlit_storage_boundary()

    assert boundary.platform_database_url.startswith("postgresql+psycopg://")
    assert boundary.chainlit_database_url == f"sqlite+aiosqlite:///{history_path}"
    assert boundary.chainlit_history_path == history_path
    assert boundary.shared_database is False
