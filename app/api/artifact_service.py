from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.models import Artifact, WorkflowRun


def list_run_artifacts(db: Session, run_id: str) -> list[dict[str, str]]:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return [
        {"id": artifact.id, "kind": artifact.kind, "path": artifact.path, "sha256": artifact.sha256}
        for artifact in run.artifacts
    ]


def get_artifact_file(db: Session, artifact_id: str) -> FileResponse:
    artifact = db.get(Artifact, artifact_id)
    if artifact is None:
        raise HTTPException(status_code=404, detail="artifact not found")
    path = Path(artifact.path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="artifact file missing")
    return FileResponse(path)
