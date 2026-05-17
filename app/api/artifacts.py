from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db

from .artifact_service import get_artifact_file, list_run_artifacts
from .auth import require_api_access


router = APIRouter(
    prefix="/api",
    tags=["artifacts"],
    dependencies=[Depends(require_api_access)],
)


@router.get("/runs/{run_id}/artifacts")
async def list_artifacts(run_id: str, db: Session = Depends(get_db)) -> list[dict[str, str]]:
    return list_run_artifacts(db, run_id)


@router.get("/artifacts/{artifact_id}")
async def get_artifact(artifact_id: str, db: Session = Depends(get_db)) -> FileResponse:
    return get_artifact_file(db, artifact_id)
