from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote

try:
    from chainlit.data.storage_clients.base import BaseStorageClient as _BaseStorageClient
except ModuleNotFoundError:
    _BaseStorageClient = object


ROOT_DIR = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class ChainlitLogin:
    username: str
    password: str


@dataclass(frozen=True)
class ChainlitStorageBoundary:
    platform_database_url: str
    chainlit_database_url: str
    chainlit_history_path: Path
    chainlit_uploads_dir: Path
    shared_database: bool


def get_chainlit_login() -> ChainlitLogin:
    return ChainlitLogin(
        username=os.getenv("CHAINLIT_LOCAL_USERNAME", "admin"),
        password=os.getenv("CHAINLIT_LOCAL_PASSWORD", "agentic-local"),
    )


def get_chainlit_history_db_path() -> Path:
    configured = os.getenv("CHAINLIT_HISTORY_DB_PATH")
    if configured:
        return Path(configured).expanduser().resolve()
    return ROOT_DIR / ".runtime" / "chainlit_history.db"


def get_chainlit_uploads_dir() -> Path:
    configured = os.getenv("CHAINLIT_UPLOADS_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return ROOT_DIR / "public" / "chainlit" / "uploads"


def _normalize_chainlit_object_key(object_key: str) -> str:
    normalized = object_key.replace("\\", "/").strip()
    if not normalized or normalized.startswith("/"):
        raise ValueError("Invalid Chainlit object key")
    if len(normalized) >= 2 and normalized[1] == ":":
        raise ValueError("Invalid Chainlit object key")
    parts = normalized.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError("Invalid Chainlit object key")
    return "/".join(parts)


def get_chainlit_upload_public_url(object_key: str) -> str:
    normalized = _normalize_chainlit_object_key(object_key)
    quoted = "/".join(quote(part) for part in normalized.split("/"))
    return f"/public/chainlit/uploads/{quoted}"


def build_chainlit_database_url() -> str:
    return f"sqlite+aiosqlite:///{get_chainlit_history_db_path()}"


def utc_timestamp() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _parse_iso_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    normalized = value.strip()
    if not normalized:
        return None
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def normalize_chainlit_thread_timestamps(db_path: Path | None = None) -> int:
    path = db_path or get_chainlit_history_db_path()
    if not path.exists():
        return 0
    repaired = 0
    with sqlite3.connect(path) as connection:
        rows = connection.execute(
            """
            SELECT
                t.id,
                t."createdAt" AS thread_created_at,
                MIN(s."createdAt") AS first_step_created_at
            FROM threads t
            JOIN steps s ON s."threadId" = t.id
            GROUP BY t.id, t."createdAt"
            """
        ).fetchall()
        for thread_id, thread_created_at, first_step_created_at in rows:
            thread_dt = _parse_iso_timestamp(thread_created_at)
            first_step_dt = _parse_iso_timestamp(first_step_created_at)
            if thread_dt is None or first_step_dt is None:
                continue
            if thread_dt <= first_step_dt:
                continue
            connection.execute(
                'UPDATE threads SET "createdAt" = ? WHERE id = ?',
                (first_step_created_at, thread_id),
            )
            repaired += 1
    return repaired


class ChainlitSQLiteDataLayer:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        try:
            from chainlit.data.sql_alchemy import SQLAlchemyDataLayer
        except ModuleNotFoundError:
            class LocalOnlyDataLayer:
                def __init__(self, storage_provider: ChainlitLocalStorageClient) -> None:
                    self.storage_provider = storage_provider

            self._delegate = LocalOnlyDataLayer(ChainlitLocalStorageClient())
            return

        class UTCDataLayer(SQLAlchemyDataLayer):
            async def get_current_timestamp(self) -> str:
                return utc_timestamp()

        kwargs.setdefault("storage_provider", ChainlitLocalStorageClient())
        self._delegate = UTCDataLayer(*args, **kwargs)

    async def get_current_timestamp(self) -> str:
        return utc_timestamp()

    def __getattr__(self, name: str) -> Any:
        if self._delegate is None:
            raise AttributeError(name)
        return getattr(self._delegate, name)


def describe_chainlit_storage_boundary() -> ChainlitStorageBoundary:
    history_path = get_chainlit_history_db_path()
    platform_database_url = os.getenv("DATABASE_URL")
    if not platform_database_url:
        from app.core.config import get_settings

        platform_database_url = get_settings().database_url
    return ChainlitStorageBoundary(
        platform_database_url=platform_database_url,
        chainlit_database_url=build_chainlit_database_url(),
        chainlit_history_path=history_path,
        chainlit_uploads_dir=get_chainlit_uploads_dir(),
        shared_database=False,
    )


def init_chainlit_history_database(db_path: Path | None = None) -> Path:
    path = db_path or get_chainlit_history_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                identifier TEXT NOT NULL UNIQUE,
                metadata TEXT,
                "createdAt" TEXT
            );

            CREATE TABLE IF NOT EXISTS threads (
                id TEXT PRIMARY KEY,
                "createdAt" TEXT,
                name TEXT,
                "userId" TEXT,
                "userIdentifier" TEXT,
                tags TEXT,
                metadata TEXT
            );

            CREATE TABLE IF NOT EXISTS steps (
                id TEXT PRIMARY KEY,
                name TEXT,
                type TEXT,
                "threadId" TEXT,
                "parentId" TEXT,
                command TEXT,
                modes TEXT,
                streaming INTEGER,
                "waitForAnswer" INTEGER,
                "isError" INTEGER,
                metadata TEXT,
                tags TEXT,
                input TEXT,
                output TEXT,
                "createdAt" TEXT,
                start TEXT,
                "end" TEXT,
                generation TEXT,
                "showInput" TEXT,
                "defaultOpen" INTEGER,
                "autoCollapse" INTEGER,
                language TEXT,
                icon TEXT
            );

            CREATE TABLE IF NOT EXISTS elements (
                id TEXT PRIMARY KEY,
                "threadId" TEXT,
                type TEXT,
                "chainlitKey" TEXT,
                path TEXT,
                url TEXT,
                "objectKey" TEXT,
                name TEXT,
                props TEXT,
                display TEXT,
                size TEXT,
                language TEXT,
                page INTEGER,
                "autoPlay" INTEGER,
                "playerConfig" TEXT,
                "forId" TEXT,
                mime TEXT
            );

            CREATE TABLE IF NOT EXISTS feedbacks (
                id TEXT PRIMARY KEY,
                "forId" TEXT,
                "threadId" TEXT,
                value INTEGER,
                comment TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_chainlit_threads_userIdentifier_createdAt
            ON threads ("userIdentifier", "createdAt");

            CREATE INDEX IF NOT EXISTS idx_chainlit_steps_threadId_createdAt
            ON steps ("threadId", "createdAt");

            CREATE INDEX IF NOT EXISTS idx_chainlit_elements_threadId_forId
            ON elements ("threadId", "forId");

            CREATE INDEX IF NOT EXISTS idx_chainlit_feedbacks_threadId_forId
            ON feedbacks ("threadId", "forId");
            """
        )
    normalize_chainlit_thread_timestamps(path)
    return path


class ChainlitLocalStorageClient(_BaseStorageClient):
    async def upload_file(
        self,
        object_key: str,
        data: bytes | str,
        mime: str = "application/octet-stream",
        overwrite: bool = True,
        content_disposition: str | None = None,
    ) -> dict[str, Any]:
        del mime, content_disposition
        normalized = _normalize_chainlit_object_key(object_key)
        uploads_dir = get_chainlit_uploads_dir()
        destination = (uploads_dir / Path(*normalized.split("/"))).resolve()
        base = uploads_dir.resolve()
        if not destination.is_relative_to(base):
            raise ValueError("Invalid Chainlit object key")
        if destination.exists() and not overwrite:
            return {
                "object_key": normalized,
                "url": get_chainlit_upload_public_url(normalized),
            }
        destination.parent.mkdir(parents=True, exist_ok=True)
        content = data.encode("utf-8") if isinstance(data, str) else data
        destination.write_bytes(content)
        return {
            "object_key": normalized,
            "url": get_chainlit_upload_public_url(normalized),
        }

    async def delete_file(self, object_key: str) -> bool:
        normalized = _normalize_chainlit_object_key(object_key)
        uploads_dir = get_chainlit_uploads_dir()
        destination = (uploads_dir / Path(*normalized.split("/"))).resolve()
        base = uploads_dir.resolve()
        if not destination.is_relative_to(base):
            raise ValueError("Invalid Chainlit object key")
        if not destination.exists():
            return False
        destination.unlink()
        return True

    async def get_read_url(self, object_key: str) -> str:
        return get_chainlit_upload_public_url(object_key)

    async def close(self) -> None:
        return None


@lru_cache(maxsize=1)
def get_chainlit_data_layer():
    init_chainlit_history_database()
    return ChainlitSQLiteDataLayer(conninfo=build_chainlit_database_url())
