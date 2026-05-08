from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from temporalio.client import Client

from app.core.config import get_settings
from app.db.models import WorkflowRun
from app.db.session import get_db
from app.workflows.sdlc_workflow import SDLCWorkflow


router = APIRouter(prefix="/api", tags=["runs"])


class RunCreateRequest(BaseModel):
    requirement: str = Field(min_length=3)
    project_path: str | None = None
    base_ref: str = "HEAD"
    repo_url: str | None = None


class RunCreateResponse(BaseModel):
    run_id: str
    temporal_workflow_id: str
    status: str


def _run_to_dict(run: WorkflowRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "temporal_workflow_id": run.temporal_workflow_id,
        "requirement": run.requirement,
        "status": run.status,
        "repo_url": run.repo_url,
        "project_path": run.project_path,
        "worktree_path": run.worktree_path,
        "branch_name": run.branch_name,
        "steps": [
            {
                "id": step.id,
                "name": step.name,
                "status": step.status,
                "attempt": step.attempt,
                "summary": step.summary,
            }
            for step in run.steps
        ],
        "gate_results": [
            {
                "id": gate.id,
                "gate_name": gate.gate_name,
                "command": gate.command,
                "exit_code": gate.exit_code,
                "log_path": gate.log_path,
                "passed": gate.passed,
            }
            for gate in run.gate_results
        ],
        "artifacts": [
            {
                "id": artifact.id,
                "kind": artifact.kind,
                "path": artifact.path,
                "sha256": artifact.sha256,
            }
            for artifact in run.artifacts
        ],
    }


@router.post("/runs", response_model=RunCreateResponse)
async def create_run(request: RunCreateRequest, db: Session = Depends(get_db)) -> RunCreateResponse:
    settings = get_settings()
    run_id = str(uuid.uuid4())
    temporal_workflow_id = f"sdlc-{run_id}"
    run = WorkflowRun(
        id=run_id,
        temporal_workflow_id=temporal_workflow_id,
        requirement=request.requirement,
        status="intake",
        repo_url=request.repo_url,
        project_path=request.project_path,
    )
    db.add(run)
    db.commit()

    payload = {
        "run_id": run_id,
        "temporal_workflow_id": temporal_workflow_id,
        "requirement": request.requirement,
        "project_path": request.project_path,
        "base_ref": request.base_ref,
        "repo_url": request.repo_url,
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


@router.get("/runs/{run_id}")
async def get_run(run_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return _run_to_dict(run)

