from __future__ import annotations

from typing import Any


def build_trace_context(
    *,
    run_id: str,
    temporal_workflow_id: str | None = None,
    task_id: str | None = None,
    worker_role: str | None = None,
    status: str | None = None,
    step: str | None = None,
    thread_id: str | None = None,
    resumed_from_thread_id: str | None = None,
    resumed_from_run_id: str | None = None,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "temporal_workflow_id": temporal_workflow_id,
        "task_id": task_id,
        "worker_role": worker_role,
        "status": status,
        "step": step,
        "thread_id": thread_id,
        "resumed_from_thread_id": resumed_from_thread_id,
        "resumed_from_run_id": resumed_from_run_id,
    }
