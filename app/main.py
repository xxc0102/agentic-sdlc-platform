from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import approvals, artifacts, runs
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    init_db()
    yield


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
app.include_router(runs.router)
app.include_router(approvals.router)
app.include_router(artifacts.router)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": get_settings().app_name}

