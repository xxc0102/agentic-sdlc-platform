from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db

from .approvals_service import signal_run
from .auth import require_api_access
from .run_service import get_run_or_404


router = APIRouter(
    prefix="/api",
    tags=["approvals"],
    dependencies=[Depends(require_api_access)],
)


class ApprovalRequest(BaseModel):
    feedback: str | None = None


class RejectionRequest(BaseModel):
    feedback: str


class CancelRequest(BaseModel):
    reason: str


@router.post("/runs/{run_id}/approve-spec")
async def approve_spec(
    run_id: str,
    request: ApprovalRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = get_run_or_404(db, run_id)
    await signal_run(run, "approve_spec", request.feedback)
    run.status = "approved"
    db.commit()
    return {"status": "approval_sent"}


@router.post("/runs/{run_id}/approve-technical")
async def approve_technical(
    run_id: str,
    request: ApprovalRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = get_run_or_404(db, run_id)
    await signal_run(run, "approve_technical", request.feedback)
    run.status = "technical_approved"
    db.commit()
    return {"status": "technical_approval_sent"}


@router.post("/runs/{run_id}/reject-technical")
async def reject_technical(
    run_id: str,
    request: RejectionRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = get_run_or_404(db, run_id)
    await signal_run(run, "reject_technical", request.feedback)
    run.status = "technical_rejected"
    db.commit()
    return {"status": "technical_rejection_sent"}


@router.post("/runs/{run_id}/reject-spec")
async def reject_spec(
    run_id: str,
    request: RejectionRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = get_run_or_404(db, run_id)
    await signal_run(run, "reject_spec", request.feedback)
    run.status = "spec_rejected"
    db.commit()
    return {"status": "rejection_sent"}


@router.post("/runs/{run_id}/approve-deploy")
async def approve_deploy(
    run_id: str,
    request: ApprovalRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = get_run_or_404(db, run_id)
    await signal_run(run, "approve_deploy", request.feedback)
    run.status = "deploy_approved"
    db.commit()
    return {"status": "deploy_approval_sent"}


@router.post("/runs/{run_id}/reject-deploy")
async def reject_deploy(
    run_id: str,
    request: RejectionRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = get_run_or_404(db, run_id)
    await signal_run(run, "reject_deploy", request.feedback)
    run.status = "deploy_rejected"
    db.commit()
    return {"status": "deploy_rejection_sent"}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(
    run_id: str,
    request: CancelRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    run = get_run_or_404(db, run_id)
    await signal_run(run, "cancel_run", request.reason)
    run.status = "cancelled"
    db.commit()
    return {"status": "cancel_sent"}
