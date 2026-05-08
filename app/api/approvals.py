from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from temporalio.client import Client

from app.core.config import get_settings
from app.db.models import WorkflowRun
from app.db.session import get_db
from app.workflows.sdlc_workflow import SDLCWorkflow


router = APIRouter(prefix="/api", tags=["approvals"])


class ApprovalRequest(BaseModel):
    feedback: str | None = None


class RejectionRequest(BaseModel):
    feedback: str


class CancelRequest(BaseModel):
    reason: str


async def _signal(run: WorkflowRun, signal_name: str, payload: str | None) -> None:
    settings = get_settings()
    if not settings.start_temporal_workflows:
        return
    client = await Client.connect(settings.temporal_address)
    handle = client.get_workflow_handle(run.temporal_workflow_id)
    if signal_name == "approve_spec":
        await handle.signal(SDLCWorkflow.approve_spec, payload)
    elif signal_name == "reject_spec":
        await handle.signal(SDLCWorkflow.reject_spec, payload or "")
    elif signal_name == "cancel_run":
        await handle.signal(SDLCWorkflow.cancel_run, payload or "cancelled")


@router.post("/runs/{run_id}/approve-spec")
async def approve_spec(
    run_id: str,
    request: ApprovalRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    await _signal(run, "approve_spec", request.feedback)
    run.status = "approved"
    db.commit()
    return {"status": "approval_sent"}


@router.post("/runs/{run_id}/reject-spec")
async def reject_spec(
    run_id: str,
    request: RejectionRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    await _signal(run, "reject_spec", request.feedback)
    run.status = "spec_rejected"
    db.commit()
    return {"status": "rejection_sent"}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(
    run_id: str,
    request: CancelRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    await _signal(run, "cancel_run", request.reason)
    run.status = "cancelled"
    db.commit()
    return {"status": "cancel_sent"}

