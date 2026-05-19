from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.session import get_db

from .approvals_service import signal_run
from .auth import require_api_access
from .run_presenter import codex_log_payload, run_list_item, run_summary, run_to_dict
from .run_service import (
    RunCreateRequest,
    RunCreateResponse,
    WorkerContinueRequest,
    continue_worker_or_error,
    create_run as create_run_service,
    get_run_or_404,
    has_unfinished_workers,
    latest_failure_requires_worker_resume,
    list_recent_runs,
    resume_worker_pipeline_or_error,
    safe_temporal_activity_refs,
)
from .run_stream import build_run_stream


router = APIRouter(
    prefix="/api",
    tags=["runs"],
    dependencies=[Depends(require_api_access)],
)


@router.post("/runs", response_model=RunCreateResponse)
async def create_run(
    request: RunCreateRequest,
    db: Session = Depends(get_db),
) -> RunCreateResponse:
    try:
        return await create_run_service(request, db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/runs")
async def list_runs(limit: int = 20, db: Session = Depends(get_db)) -> dict[str, Any]:
    runs = list_recent_runs(db, limit)
    return {"runs": [run_list_item(run) for run in runs]}


@router.get("/runs/{run_id}/codex-log")
async def get_codex_log(run_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    run = get_run_or_404(db, run_id)
    return codex_log_payload(run)


@router.get("/runs/{run_id}/summary")
async def get_run_summary(run_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    run = get_run_or_404(db, run_id)
    temporal_activity_refs = await safe_temporal_activity_refs(run)
    return run_summary(run, temporal_activity_refs)


@router.get("/runs/{run_id}/stream")
async def stream_run(run_id: str) -> StreamingResponse:
    return build_run_stream(run_id)


@router.post("/runs/{run_id}/workers/{worker_id}/continue")
async def continue_worker(
    run_id: str,
    worker_id: str,
    request: WorkerContinueRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    get_run_or_404(db, run_id)
    return continue_worker_or_error(run_id, worker_id, request.instruction)


@router.post("/runs/{run_id}/resume-workers")
async def resume_workers(
    run_id: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    run = get_run_or_404(db, run_id)
    if run.status == "failed":
        if has_unfinished_workers(run_id) or latest_failure_requires_worker_resume(db, run_id):
            await signal_run(run, "resume_workers", "Resume planned Codex workers.")
            return {"status": "worker_resume_signal_sent"}
        await signal_run(run, "resume_gates", "Resume workflow gates.")
        return {"status": "gate_resume_signal_sent"}
    return resume_worker_pipeline_or_error(run_id)


@router.get("/runs/{run_id}")
async def get_run(run_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    run = get_run_or_404(db, run_id)
    temporal_activity_refs = await safe_temporal_activity_refs(run)
    return run_to_dict(run, temporal_activity_refs)
