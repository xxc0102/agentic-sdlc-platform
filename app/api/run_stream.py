from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.models import WorkflowRun
from app.db.session import get_engine

from .run_presenter import run_summary
from .run_service import safe_temporal_activity_refs


async def iter_run_events(run_id: str) -> AsyncIterator[str]:
    for _ in range(120):
        with Session(get_engine(), expire_on_commit=False) as db:
            run = db.get(WorkflowRun, run_id)
            if run is None:
                payload = {"error": "run not found"}
                yield f"event: error\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
                return
            temporal_activity_refs = await safe_temporal_activity_refs(run)
            payload = run_summary(run, temporal_activity_refs)
        yield f"event: run\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
        if payload["is_terminal"]:
            return
        await asyncio.sleep(2)


def build_run_stream(run_id: str) -> StreamingResponse:
    return StreamingResponse(iter_run_events(run_id), media_type="text/event-stream")
