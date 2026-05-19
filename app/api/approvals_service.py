from __future__ import annotations

from temporalio.client import Client

from app.core.config import get_settings
from app.db.models import WorkflowRun
from app.workflows.sdlc_workflow import SDLCWorkflow


async def signal_run(run: WorkflowRun, signal_name: str, payload: str | None) -> None:
    settings = get_settings()
    if not settings.start_temporal_workflows:
        return
    client = await Client.connect(settings.temporal_address)
    handle = client.get_workflow_handle(run.temporal_workflow_id)
    if signal_name == "approve_technical":
        await handle.signal(SDLCWorkflow.approve_technical, payload)
    elif signal_name == "reject_technical":
        await handle.signal(SDLCWorkflow.reject_technical, payload or "")
    elif signal_name == "approve_spec":
        await handle.signal(SDLCWorkflow.approve_spec, payload)
    elif signal_name == "reject_spec":
        await handle.signal(SDLCWorkflow.reject_spec, payload or "")
    elif signal_name == "approve_deploy":
        await handle.signal(SDLCWorkflow.approve_deploy, payload)
    elif signal_name == "reject_deploy":
        await handle.signal(SDLCWorkflow.reject_deploy, payload or "")
    elif signal_name == "resume_workers":
        await handle.signal(SDLCWorkflow.resume_workers, payload)
    elif signal_name == "resume_gates":
        await handle.signal(SDLCWorkflow.resume_gates, payload)
    elif signal_name == "cancel_run":
        await handle.signal(SDLCWorkflow.cancel_run, payload or "cancelled")
