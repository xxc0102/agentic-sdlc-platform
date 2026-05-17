from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from temporalio.client import Client

from app.core.config import get_settings
from app.core.project_paths import ensure_project_path_allowed
from app.db.models import WorkflowRun
from app.workflows.activities import continue_codex_worker_task
from app.workflows.sdlc_workflow import SDLCWorkflow
from app.workflows.temporal_history import (
    TemporalActivityRef,
    fetch_temporal_activity_refs,
)


class RunCreateRequest(BaseModel):
    requirement: str = Field(min_length=3)
    project_path: str | None = None
    base_ref: str = "HEAD"
    repo_url: str | None = None
    codex_session_mode: str | None = Field(default=None, pattern="^(fresh|resume)$")


class RunCreateResponse(BaseModel):
    run_id: str
    temporal_workflow_id: str
    status: str


class WorkerContinueRequest(BaseModel):
    instruction: str = Field(min_length=3)


def get_run_or_404(db: Session, run_id: str) -> WorkflowRun:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run


def list_recent_runs(db: Session, limit: int) -> list[WorkflowRun]:
    safe_limit = min(max(limit, 1), 100)
    return (
        db.query(WorkflowRun)
        .order_by(WorkflowRun.created_at.desc(), WorkflowRun.id.desc())
        .limit(safe_limit)
        .all()
    )


async def safe_temporal_activity_refs(run: WorkflowRun) -> list[TemporalActivityRef]:
    settings = get_settings()
    if not settings.start_temporal_workflows:
        return []
    try:
        return await asyncio.wait_for(
            fetch_temporal_activity_refs(settings.temporal_address, run.temporal_workflow_id),
            timeout=5,
        )
    except Exception:
        return []


def continue_worker_or_error(run_id: str, worker_id: str, instruction: str) -> dict[str, Any]:
    try:
        return continue_codex_worker_task(run_id, worker_id, instruction)
    except ValueError as exc:
        detail = str(exc)
        status_code = 404 if "not found" in detail else 409
        raise HTTPException(status_code=status_code, detail=detail) from exc


async def create_run(request: RunCreateRequest, db: Session) -> RunCreateResponse:
    settings = get_settings()
    validated_project_path = ensure_project_path_allowed(request.project_path, settings)
    run_id = str(uuid.uuid4())
    temporal_workflow_id = f"sdlc-{run_id}"
    now = datetime.now(UTC)
    run = WorkflowRun(
        id=run_id,
        temporal_workflow_id=temporal_workflow_id,
        requirement=request.requirement,
        status="intake",
        repo_url=request.repo_url,
        project_path=str(validated_project_path) if validated_project_path else None,
        created_at=now,
        updated_at=now,
    )
    db.add(run)
    db.commit()

    payload = {
        "run_id": run_id,
        "temporal_workflow_id": temporal_workflow_id,
        "requirement": request.requirement,
        "project_path": str(validated_project_path) if validated_project_path else None,
        "base_ref": request.base_ref,
        "repo_url": request.repo_url,
        "codex_session_mode": request.codex_session_mode or settings.codex_session_mode,
    }
    if settings.start_temporal_workflows:
        try:
            client = await Client.connect(settings.temporal_address)
            await client.start_workflow(
                SDLCWorkflow.run,
                payload,
                id=temporal_workflow_id,
                task_queue=settings.temporal_task_queue,
            )
        except Exception as exc:  # pragma: no cover - network/runtime boundary
            run.status = "temporal_start_failed"
            db.commit()
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    return RunCreateResponse(
        run_id=run_id,
        temporal_workflow_id=temporal_workflow_id,
        status=run.status,
    )
