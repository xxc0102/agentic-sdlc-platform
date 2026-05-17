from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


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


def build_chainlit_database_url() -> str:
    return f"sqlite+aiosqlite:///{get_chainlit_history_db_path()}"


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
    return path


@lru_cache(maxsize=1)
def get_chainlit_data_layer():
    from chainlit.data.sql_alchemy import SQLAlchemyDataLayer

    init_chainlit_history_database()
    return SQLAlchemyDataLayer(conninfo=build_chainlit_database_url())
