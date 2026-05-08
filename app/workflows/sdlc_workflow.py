from __future__ import annotations

from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy


ACTIVITY_TIMEOUT = timedelta(minutes=10)
INFRA_RETRY = RetryPolicy(maximum_attempts=3)


@workflow.defn
class SDLCWorkflow:
    def __init__(self) -> None:
        self._spec_decision: str | None = None
        self._spec_feedback: str | None = None
        self._cancel_reason: str | None = None

    @workflow.run
    async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        await workflow.execute_activity(
            "create_run_record",
            payload,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=INFRA_RETRY,
        )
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
        prepared = await workflow.execute_activity(
            "prepare_worktree",
            {**payload, **plan},
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=INFRA_RETRY,
        )
        implemented = await workflow.execute_activity(
            "run_codex_implementation",
            {**payload, **plan, **prepared},
            start_to_close_timeout=ACTIVITY_TIMEOUT,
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
        report = await workflow.execute_activity(
            "generate_acceptance_report",
            {**payload, **prepared, **implemented, **build, **test, **review, **deploy},
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=INFRA_RETRY,
        )
        await workflow.execute_activity(
            "archive_run",
            {**payload, **prepared, **implemented, **build, **test, **review, **deploy, **report},
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=INFRA_RETRY,
        )
        return {"run_id": payload["run_id"], "status": "completed"}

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

