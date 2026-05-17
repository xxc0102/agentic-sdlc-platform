from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy


ACTIVITY_TIMEOUT = timedelta(minutes=10)
CODEX_ACTIVITY_TIMEOUT = timedelta(minutes=60)
INFRA_RETRY = RetryPolicy(maximum_attempts=3)


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _worker_execution_layers(workers: list[dict[str, Any]]) -> list[list[str]]:
    roles = [str(worker.get("role") or "").strip() for worker in workers]
    if any(not role for role in roles):
        raise ValueError("worker role cannot be empty")
    if len(set(roles)) != len(roles):
        raise ValueError("worker roles must be unique")

    by_role = {role: worker for role, worker in zip(roles, workers, strict=True)}
    pending = dict(by_role)
    completed: set[str] = set()
    layers: list[list[str]] = []
    while pending:
        ready = [
            role
            for role, worker in pending.items()
            if all(dep in completed for dep in _string_list(worker.get("depends_on")))
        ]
        if not ready:
            raise ValueError("worker dependencies contain a cycle")
        layers.append(ready)
        for role in ready:
            pending.pop(role)
            completed.add(role)
    return layers


def _worker_activity_id(worker: dict[str, Any]) -> str:
    sequence = int(worker.get("sequence") or 0)
    role = str(worker.get("role") or "worker")
    safe_role = "".join(char if char.isalnum() or char in {"_", "-"} else "-" for char in role)
    return f"codex-worker-{sequence:02d}-{safe_role or 'worker'}"


@workflow.defn
class SDLCWorkflow:
    def __init__(self) -> None:
        self._technical_decision: str | None = None
        self._technical_feedback: str | None = None
        self._spec_decision: str | None = None
        self._spec_feedback: str | None = None
        self._cancel_reason: str | None = None

    @workflow.run
    async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            await workflow.execute_activity(
                "create_run_record",
                payload,
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            technical: dict[str, Any] = {}
            if workflow.patched("technical-decisions-v1"):
                technical = await workflow.execute_activity(
                    "generate_technical_decisions",
                    payload,
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                    retry_policy=INFRA_RETRY,
                )
                await workflow.execute_activity(
                    "mark_run_status",
                    {"run_id": payload["run_id"], "status": "technical_review"},
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                    retry_policy=INFRA_RETRY,
                )

                while True:
                    await workflow.wait_condition(
                        lambda: self._technical_decision is not None
                        or self._cancel_reason is not None
                    )
                    if self._cancel_reason is not None:
                        await workflow.execute_activity(
                            "mark_run_status",
                            {
                                "run_id": payload["run_id"],
                                "status": "cancelled",
                                "summary": self._cancel_reason,
                            },
                            start_to_close_timeout=ACTIVITY_TIMEOUT,
                            retry_policy=INFRA_RETRY,
                        )
                        return {"run_id": payload["run_id"], "status": "cancelled"}
                    if self._technical_decision == "approved":
                        break
                    payload = {**payload, "technical_feedback": self._technical_feedback}
                    self._technical_decision = None
                    self._technical_feedback = None
                    technical = await workflow.execute_activity(
                        "generate_technical_decisions",
                        payload,
                        start_to_close_timeout=ACTIVITY_TIMEOUT,
                        retry_policy=INFRA_RETRY,
                    )

                payload = {**payload, **technical}

            if self._cancel_reason is not None:
                await workflow.execute_activity(
                    "mark_run_status",
                    {
                        "run_id": payload["run_id"],
                        "status": "cancelled",
                        "summary": self._cancel_reason,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                    retry_policy=INFRA_RETRY,
                )
                return {"run_id": payload["run_id"], "status": "cancelled"}
            await workflow.execute_activity(
                "generate_spec",
                payload,
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            await workflow.execute_activity(
                "mark_run_status",
                {"run_id": payload["run_id"], "status": "spec_waiting"},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )

            while True:
                await workflow.wait_condition(
                    lambda: self._spec_decision is not None or self._cancel_reason is not None
                )
                if self._cancel_reason is not None:
                    await workflow.execute_activity(
                        "mark_run_status",
                        {
                            "run_id": payload["run_id"],
                            "status": "cancelled",
                            "summary": self._cancel_reason,
                        },
                        start_to_close_timeout=ACTIVITY_TIMEOUT,
                        retry_policy=INFRA_RETRY,
                    )
                    return {"run_id": payload["run_id"], "status": "cancelled"}
                if self._spec_decision == "approved":
                    break
                payload = {**payload, "spec_feedback": self._spec_feedback}
                self._spec_decision = None
                self._spec_feedback = None
                await workflow.execute_activity(
                    "generate_spec",
                    payload,
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                    retry_policy=INFRA_RETRY,
                )

            await workflow.execute_activity(
                "mark_run_status",
                {"run_id": payload["run_id"], "status": "planning"},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            plan = await workflow.execute_activity(
                "generate_plan",
                payload,
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            worker_plan: dict[str, Any] = {}
            if workflow.patched("worker-plan-v1"):
                worker_plan = await workflow.execute_activity(
                    "generate_worker_plan",
                    {**payload, **plan},
                    start_to_close_timeout=CODEX_ACTIVITY_TIMEOUT,
                    retry_policy=INFRA_RETRY,
                )
            prepared = await workflow.execute_activity(
                "prepare_worktree",
                {**payload, **plan, **worker_plan},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            if workflow.patched("worker-activity-fanout-v1"):
                worker_tasks = worker_plan.get("worker_tasks") or []
                if worker_tasks:
                    worker_by_role = {str(worker["role"]): worker for worker in worker_tasks}
                    worker_layers = _worker_execution_layers(worker_tasks)
                    worker_results: list[dict[str, Any]] = []
                    for layer in worker_layers:
                        layer_results = await asyncio.gather(
                            *[
                                workflow.execute_activity(
                                    "run_codex_worker_task",
                                    {
                                        **payload,
                                        **plan,
                                        **worker_plan,
                                        **prepared,
                                        "worker": worker_by_role[role],
                                    },
                                    start_to_close_timeout=CODEX_ACTIVITY_TIMEOUT,
                                    retry_policy=INFRA_RETRY,
                                    activity_id=_worker_activity_id(worker_by_role[role]),
                                    summary=f"Codex worker: {role}",
                                )
                                for role in layer
                            ]
                        )
                        worker_results.extend(layer_results)
                        if any(result.get("status") != "succeeded" for result in layer_results):
                            break
                    implemented = await workflow.execute_activity(
                        "finalize_codex_worker_tasks",
                        {
                            **payload,
                            **plan,
                            **worker_plan,
                            **prepared,
                            "worker_results": worker_results,
                            "worker_execution_layers": worker_layers,
                        },
                        start_to_close_timeout=ACTIVITY_TIMEOUT,
                        retry_policy=INFRA_RETRY,
                        activity_id="codex-workers-finalize",
                        summary="Finalize Codex worker results",
                    )
                    if implemented.get("worker_failed"):
                        raise RuntimeError(
                            f"Codex worker tasks failed: {', '.join(implemented.get('failed_roles') or [])}"
                        )
                else:
                    implemented = await workflow.execute_activity(
                        "run_codex_implementation",
                        {**payload, **plan, **worker_plan, **prepared},
                        start_to_close_timeout=CODEX_ACTIVITY_TIMEOUT,
                        retry_policy=INFRA_RETRY,
                    )
            elif workflow.patched("worker-execution-v1"):
                implemented = await workflow.execute_activity(
                    "run_codex_worker_tasks",
                    {**payload, **plan, **worker_plan, **prepared},
                    start_to_close_timeout=CODEX_ACTIVITY_TIMEOUT,
                    retry_policy=INFRA_RETRY,
                )
            else:
                implemented = await workflow.execute_activity(
                    "run_codex_implementation",
                    {**payload, **plan, **worker_plan, **prepared},
                    start_to_close_timeout=CODEX_ACTIVITY_TIMEOUT,
                    retry_policy=INFRA_RETRY,
                )
            build = await workflow.execute_activity(
                "run_build_gate",
                {**payload, **prepared, **implemented},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            test = await workflow.execute_activity(
                "run_test_gate",
                {**payload, **prepared, **implemented, **build},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            review = await workflow.execute_activity(
                "run_review_gate",
                {**payload, **prepared, **implemented, **build, **test},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            deploy = await workflow.execute_activity(
                "run_deploy_gate",
                {**payload, **prepared, **implemented, **build, **test, **review},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            pr_review = await workflow.execute_activity(
                "generate_pr_review_draft",
                {**payload, **prepared, **implemented, **build, **test, **review, **deploy},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            report = await workflow.execute_activity(
                "generate_acceptance_report",
                {
                    **payload,
                    **prepared,
                    **implemented,
                    **build,
                    **test,
                    **review,
                    **deploy,
                    **pr_review,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            await workflow.execute_activity(
                "archive_run",
                {
                    **payload,
                    **prepared,
                    **implemented,
                    **build,
                    **test,
                    **review,
                    **deploy,
                    **pr_review,
                    **report,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            return {"run_id": payload["run_id"], "status": "completed"}
        except Exception as exc:
            await workflow.execute_activity(
                "mark_run_status",
                {
                    "run_id": payload["run_id"],
                    "status": "failed",
                    "summary": str(exc)[:500],
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=INFRA_RETRY,
            )
            raise

    @workflow.signal
    async def approve_technical(self, feedback: str | None = None) -> None:
        self._technical_decision = "approved"
        self._technical_feedback = feedback

    @workflow.signal
    async def reject_technical(self, feedback: str) -> None:
        self._technical_decision = "rejected"
        self._technical_feedback = feedback

    @workflow.signal
    async def approve_spec(self, feedback: str | None = None) -> None:
        self._spec_decision = "approved"
        self._spec_feedback = feedback

    @workflow.signal
    async def reject_spec(self, feedback: str) -> None:
        self._spec_decision = "rejected"
        self._spec_feedback = feedback

    @workflow.signal
    async def cancel_run(self, reason: str) -> None:
        self._cancel_reason = reason
