from __future__ import annotations

import sqlite3

from app.chainlit_persistence import (
    ChainlitSQLiteDataLayer,
    build_chainlit_database_url,
    describe_chainlit_storage_boundary,
    get_chainlit_upload_public_url,
    get_chainlit_uploads_dir,
    get_chainlit_login,
    init_chainlit_history_database,
    normalize_chainlit_thread_timestamps,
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
    uploads_dir = tmp_path / "chainlit-uploads"
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://agentic_sdlc:agentic_sdlc@127.0.0.1:55432/agentic_sdlc",
    )
    monkeypatch.setenv("CHAINLIT_HISTORY_DB_PATH", str(history_path))
    monkeypatch.setenv("CHAINLIT_UPLOADS_DIR", str(uploads_dir))

    boundary = describe_chainlit_storage_boundary()

    assert boundary.platform_database_url.startswith("postgresql+psycopg://")
    assert boundary.chainlit_database_url == f"sqlite+aiosqlite:///{history_path}"
    assert boundary.chainlit_history_path == history_path
    assert boundary.chainlit_uploads_dir == uploads_dir
    assert boundary.shared_database is False


async def test_chainlit_sqlite_data_layer_uses_real_utc_timestamp(tmp_path):
    db_path = tmp_path / "chainlit-history.db"
    init_chainlit_history_database(db_path)
    data_layer = ChainlitSQLiteDataLayer(conninfo=f"sqlite+aiosqlite:///{db_path}")

    timestamp = await data_layer.get_current_timestamp()

    assert timestamp.endswith("Z")
    assert "+08:00" not in timestamp
    assert len(timestamp) >= len("2026-05-17T15:48:07Z")


def test_chainlit_uploads_dir_defaults_to_public_runtime_path(monkeypatch):
    monkeypatch.delenv("CHAINLIT_UPLOADS_DIR", raising=False)

    uploads_dir = get_chainlit_uploads_dir()

    assert uploads_dir.name == "uploads"
    assert uploads_dir.parent.name == "chainlit"
    assert uploads_dir.parent.parent.name == "public"


async def test_chainlit_local_storage_provider_persists_uploads_and_returns_public_url(tmp_path, monkeypatch):
    from app.chainlit_persistence import ChainlitLocalStorageClient

    uploads_dir = tmp_path / "public" / "chainlit" / "uploads"
    monkeypatch.setenv("CHAINLIT_UPLOADS_DIR", str(uploads_dir))
    storage = ChainlitLocalStorageClient()

    uploaded = await storage.upload_file(
        object_key="user-1/element-1/原型图.png",
        data=b"fake-image",
        mime="image/png",
    )

    assert uploaded == {
        "object_key": "user-1/element-1/原型图.png",
        "url": get_chainlit_upload_public_url("user-1/element-1/原型图.png"),
    }
    assert (uploads_dir / "user-1" / "element-1" / "原型图.png").read_bytes() == b"fake-image"
    assert await storage.get_read_url("user-1/element-1/原型图.png") == uploaded["url"]


async def test_chainlit_local_storage_provider_rejects_path_traversal(tmp_path, monkeypatch):
    from app.chainlit_persistence import ChainlitLocalStorageClient

    monkeypatch.setenv("CHAINLIT_UPLOADS_DIR", str(tmp_path / "uploads"))
    storage = ChainlitLocalStorageClient()

    try:
        await storage.upload_file("../secret.txt", b"secret")
    except ValueError as exc:
        assert "Invalid Chainlit object key" in str(exc)
    else:
        raise AssertionError("path traversal object keys must be rejected")


def test_chainlit_sqlite_data_layer_initializes_local_storage_provider(tmp_path):
    db_path = tmp_path / "chainlit-history.db"
    init_chainlit_history_database(db_path)

    data_layer = ChainlitSQLiteDataLayer(conninfo=f"sqlite+aiosqlite:///{db_path}")

    assert data_layer._delegate is not None
    assert data_layer._delegate.storage_provider is not None
    assert data_layer._delegate.storage_provider.__class__.__name__ == "ChainlitLocalStorageClient"


def test_normalize_chainlit_thread_timestamps_repairs_local_time_marked_as_utc(tmp_path):
    db_path = tmp_path / "chainlit-history.db"
    init_chainlit_history_database(db_path)
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            'INSERT INTO threads ("id", "createdAt", name) VALUES (?, ?, ?)',
            ("thread-1", "2026-05-17T23:48:07.477787Z", "请问在吗？"),
        )
        connection.execute(
            'INSERT INTO steps ("id", "threadId", type, output, "createdAt") VALUES (?, ?, ?, ?, ?)',
            (
                "step-1",
                "thread-1",
                "user_message",
                "请问在吗？",
                "2026-05-17T15:48:07.448363Z",
            ),
        )

    repaired = normalize_chainlit_thread_timestamps(db_path)

    assert repaired == 1
    with sqlite3.connect(db_path) as connection:
        created_at = connection.execute(
            'SELECT "createdAt" FROM threads WHERE id = ?',
            ("thread-1",),
        ).fetchone()[0]
    assert created_at == "2026-05-17T15:48:07.448363Z"
