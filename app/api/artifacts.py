from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.models import Artifact, WorkflowRun
from app.db.session import get_db


router = APIRouter(prefix="/api", tags=["artifacts"])


@router.get("/runs/{run_id}/artifacts")
async def list_artifacts(run_id: str, db: Session = Depends(get_db)) -> list[dict[str, str]]:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return [
        {"id": artifact.id, "kind": artifact.kind, "path": artifact.path, "sha256": artifact.sha256}
        for artifact in run.artifacts
    ]


@router.get("/artifacts/{artifact_id}")
async def get_artifact(artifact_id: str, db: Session = Depends(get_db)) -> FileResponse:
    artifact = db.get(Artifact, artifact_id)
    if artifact is None:
        raise HTTPException(status_code=404, detail="artifact not found")
    path = Path(artifact.path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="artifact file missing")
    return FileResponse(path)

