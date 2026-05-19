from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

from temporalio.client import Client
from temporalio.worker import Worker

from app.core.config import get_settings
from app.workflows import activities
from app.workflows.sdlc_workflow import SDLCWorkflow


async def main() -> None:
    settings = get_settings()
    client = await Client.connect(settings.temporal_address)
    with ThreadPoolExecutor(max_workers=8) as activity_executor:
        worker = Worker(
            client,
            task_queue=settings.temporal_task_queue,
            workflows=[SDLCWorkflow],
            activities=[
                activities.create_run_record,
                activities.mark_run_status,
                activities.generate_technical_decisions,
                activities.generate_spec,
                activities.generate_plan,
                activities.generate_worker_plan,
                activities.prepare_worktree,
                activities.run_codex_worker_task,
                activities.finalize_codex_worker_tasks,
                activities.resume_codex_worker_pipeline,
                activities.run_codex_worker_tasks,
                activities.run_codex_implementation,
                activities.run_build_gate,
                activities.run_test_gate,
                activities.run_review_gate,
                activities.run_acceptance_gate,
                activities.generate_deployment_plan,
                activities.run_deploy_gate,
                activities.generate_pr_review_draft,
                activities.generate_acceptance_report,
                activities.archive_run,
            ],
            activity_executor=activity_executor,
        )
        print(f"Temporal worker started on task queue {settings.temporal_task_queue}", flush=True)
        await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
