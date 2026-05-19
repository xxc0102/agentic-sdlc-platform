from __future__ import annotations

import importlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.models import CodexCall, CodexWorkerTask, WorkflowRun
from app.db.session import get_engine, init_db, reset_engine_for_tests
from app.runners.codex_exec import CodexExecResult
from app.runners.command_runner import CommandResult
from app.workflows import activities
from app.workflows.activities import continue_codex_worker_task, resume_codex_worker_pipeline


def _configure(monkeypatch, tmp_path: Path, dry_run: str = "false") -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("START_TEMPORAL_WORKFLOWS", "false")
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("CODEX_DRY_RUN", dry_run)
    monkeypatch.setenv("CODEX_SESSION_MODE", "resume")
    reset_settings_cache()
    reset_engine_for_tests()
    init_db()


def _seed_worker(tmp_path: Path, run_id: str = "77777777-7777-7777-7777-777777777777") -> tuple[str, str, Path]:
    worker_id = "worker-continue-1"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="继续 worker 测试",
                status="completed",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        session.add(
            CodexWorkerTask(
                id=worker_id,
                run_id=run_id,
                sequence=1,
                role="backend_worker",
                stage="implementation",
                status="succeeded",
                objective="维护后端文档",
                allowed_paths_json=["docs/backend.md"],
                depends_on_json=[],
                worktree_path=str(worktree_path),
                thread_id="thread-backend",
                last_summary="上一轮完成",
            )
        )
        session.commit()
    return run_id, worker_id, worktree_path


def test_continue_codex_worker_task_resumes_existing_worker_thread(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id, worker_id, worktree_path = _seed_worker(tmp_path)

    class FakeCodexExecRunner:
        def run(self, request):
            assert request.resume_thread_id == "thread-backend"
            assert request.cwd == worktree_path
            assert "继续补充后端检查说明" in request.prompt
            request.output_last_message_path.write_text("STATUS: succeeded\n\n继续执行完成\n", encoding="utf-8")
            request.json_log_path.write_text(
                "\n".join(
                    [
                        json.dumps({"type": "thread.started", "thread_id": "thread-backend"}),
                        json.dumps(
                            {
                                "type": "item.completed",
                                "item": {
                                    "type": "file_change",
                                    "changes": [
                                        {
                                            "path": str(worktree_path / "docs/backend.md"),
                                            "kind": "update",
                                        }
                                    ],
                                },
                            }
                        ),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            request.stderr_path.write_text("", encoding="utf-8")
            return CodexExecResult(
                command_result=CommandResult(
                    command=["codex", "exec", "resume", "thread-backend"],
                    cwd=request.cwd,
                    exit_code=0,
                    stdout_path=request.json_log_path,
                    stderr_path=request.stderr_path,
                ),
                output_last_message_path=request.output_last_message_path,
                json_log_path=request.json_log_path,
            )

    monkeypatch.setattr(activities, "CodexExecRunner", FakeCodexExecRunner)

    result = continue_codex_worker_task(
        run_id=run_id,
        worker_id=worker_id,
        instruction="继续补充后端检查说明",
    )

    assert result["status"] == "succeeded"
    assert result["thread_id"] == "thread-backend"
    assert result["changed_files"] == ["docs/backend.md"]
    assert Path(result["output_path"]).exists()
    with Session(get_engine()) as session:
        task = session.get(CodexWorkerTask, worker_id)
        assert task is not None
        assert task.status == "succeeded"
        assert task.thread_id == "thread-backend"
        assert task.last_summary == "STATUS: succeeded\n\n继续执行完成"
        call = session.query(CodexCall).filter_by(run_id=run_id, mode="worker_continue_resume").one()
        assert call.thread_id == "thread-backend"
        assert call.changed_files_json == ["docs/backend.md"]


def test_continue_codex_worker_task_classifies_blocked_status_as_failed(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id, worker_id, worktree_path = _seed_worker(tmp_path)

    class FakeCodexExecRunner:
        def run(self, request):
            request.output_last_message_path.write_text(
                "STATUS: blocked\n\n仍然缺少 admin-web/node_modules，无法完成构建验证。\n",
                encoding="utf-8",
            )
            request.json_log_path.write_text(
                '{"type":"thread.started","thread_id":"thread-backend"}\n',
                encoding="utf-8",
            )
            request.stderr_path.write_text("", encoding="utf-8")
            return CodexExecResult(
                command_result=CommandResult(
                    command=["codex", "exec", "resume", "thread-backend"],
                    cwd=worktree_path,
                    exit_code=0,
                    stdout_path=request.json_log_path,
                    stderr_path=request.stderr_path,
                ),
                output_last_message_path=request.output_last_message_path,
                json_log_path=request.json_log_path,
            )

    monkeypatch.setattr(activities, "CodexExecRunner", FakeCodexExecRunner)

    result = continue_codex_worker_task(
        run_id=run_id,
        worker_id=worker_id,
        instruction="继续补充说明",
    )

    assert result["status"] == "failed"
    with Session(get_engine()) as session:
        task = session.get(CodexWorkerTask, worker_id)
        assert task is not None
        assert task.status == "failed"


def test_continue_codex_worker_task_recovers_thread_id_from_worker_artifacts(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id, worker_id, worktree_path = _seed_worker(tmp_path)
    worker_dir = tmp_path / "artifacts" / run_id / "codex" / "workers" / "01-backend_worker"
    worker_dir.mkdir(parents=True)
    (worker_dir / "events.jsonl").write_text(
        '{"type":"thread.started","thread_id":"thread-from-artifact"}\n',
        encoding="utf-8",
    )
    with Session(get_engine()) as session:
        task = session.get(CodexWorkerTask, worker_id)
        assert task is not None
        task.thread_id = None
        session.commit()

    class FakeCodexExecRunner:
        def run(self, request):
            assert request.resume_thread_id == "thread-from-artifact"
            assert request.cwd == worktree_path
            request.output_last_message_path.write_text("STATUS: succeeded\n\n继续执行完成\n", encoding="utf-8")
            request.json_log_path.write_text(
                '{"type":"thread.started","thread_id":"thread-from-artifact"}\n',
                encoding="utf-8",
            )
            request.stderr_path.write_text("", encoding="utf-8")
            return CodexExecResult(
                command_result=CommandResult(
                    command=["codex", "exec", "resume", "thread-from-artifact"],
                    cwd=request.cwd,
                    exit_code=0,
                    stdout_path=request.json_log_path,
                    stderr_path=request.stderr_path,
                ),
                output_last_message_path=request.output_last_message_path,
                json_log_path=request.json_log_path,
            )

    monkeypatch.setattr(activities, "CodexExecRunner", FakeCodexExecRunner)

    result = continue_codex_worker_task(
        run_id=run_id,
        worker_id=worker_id,
        instruction="继续这个中断的 worker",
    )

    assert result["status"] == "succeeded"
    assert result["thread_id"] == "thread-from-artifact"
    with Session(get_engine()) as session:
        task = session.get(CodexWorkerTask, worker_id)
        assert task is not None
        assert task.thread_id == "thread-from-artifact"


def test_resume_codex_worker_pipeline_harvests_finished_running_worker_artifact(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id = "12121212-1212-1212-1212-121212121212"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    worker_dir = tmp_path / "artifacts" / run_id / "codex" / "workers" / "01-final_closure_fix_worker_2"
    worker_dir.mkdir(parents=True)
    (worker_dir / "output.md").write_text(
        "STATUS: blocked\n\napi/package-lock.json 仍需在有 npm registry 的环境生成。\n",
        encoding="utf-8",
    )
    (worker_dir / "events.jsonl").write_text(
        '{"type":"thread.started","thread_id":"thread-final-fix"}\n',
        encoding="utf-8",
    )
    (worker_dir / "stderr.log").write_text("", encoding="utf-8")
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="最终闭环修复",
                status="worker_executing",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        session.add(
            CodexWorkerTask(
                id="worker-running-final",
                run_id=run_id,
                sequence=1,
                role="final_closure_fix_worker_2",
                stage="implementation",
                status="running",
                objective="继续最终闭环修复",
                allowed_paths_json=["**"],
                depends_on_json=[],
                worktree_path=str(worktree_path),
                thread_id=None,
                last_summary="正在执行",
            )
        )
        session.add(
            CodexWorkerTask(
                id="worker-planned-review",
                run_id=run_id,
                sequence=2,
                role="final_closure_review_worker_2",
                stage="verification",
                status="planned",
                objective="复审最终闭环修复",
                allowed_paths_json=["**"],
                depends_on_json=["final_closure_fix_worker_2"],
                worktree_path=str(worktree_path),
                thread_id=None,
                last_summary="等待自动复审最终闭环修复结果",
            )
        )
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    with Session(get_engine()) as session:
        task = session.get(CodexWorkerTask, "worker-running-final")
        review = session.get(CodexWorkerTask, "worker-planned-review")
        next_fix = (
            session.query(CodexWorkerTask)
            .filter_by(run_id=run_id, role="final_closure_fix_worker_3")
            .one()
        )
    assert task is not None
    assert task.status == "cancelled"
    assert task.thread_id == "thread-final-fix"
    assert "api/package-lock.json" in str(task.last_summary)
    assert review is not None
    assert review.status == "cancelled"
    assert next_fix.status == "succeeded"


@pytest.mark.asyncio
async def test_continue_worker_api_returns_resume_result(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id, worker_id, _worktree_path = _seed_worker(tmp_path)

    import app.api.runs as runs_module

    importlib.reload(runs_module)
    with Session(get_engine(), expire_on_commit=False) as db:
        response = await runs_module.continue_worker(
            run_id,
            worker_id,
            runs_module.WorkerContinueRequest(instruction="继续补充说明"),
            db,
        )

    data = response
    assert data["run_id"] == run_id
    assert data["worker_id"] == worker_id
    assert data["status"] == "succeeded"
    assert "output_path" in data


def test_resume_codex_worker_pipeline_runs_planned_dependents_after_failed_worker_is_fixed(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id = "88888888-8888-8888-8888-888888888888"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="继续 worker pipeline",
                status="failed",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        for sequence, role, status, depends_on in [
            (1, "backend_worker", "succeeded", []),
            (2, "admin_worker", "succeeded", ["backend_worker"]),
            (3, "infra_worker", "planned", ["admin_worker"]),
            (4, "integration_worker", "planned", ["backend_worker", "admin_worker", "infra_worker"]),
        ]:
            session.add(
                CodexWorkerTask(
                    id=f"worker-{sequence}",
                    run_id=run_id,
                    sequence=sequence,
                    role=role,
                    stage="implementation",
                    status=status,
                    objective=f"{role} objective",
                    allowed_paths_json=["README.md"],
                    depends_on_json=depends_on,
                    worktree_path=str(worktree_path) if status == "succeeded" else None,
                    thread_id=f"thread-{role}" if status == "succeeded" else None,
                    last_summary=f"{role} done" if status == "succeeded" else "等待执行",
                )
            )
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    assert result["worker_execution_count"] == 2
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        run = session.get(WorkflowRun, run_id)
    assert [task.status for task in tasks] == ["succeeded", "succeeded", "succeeded", "succeeded"]
    assert run is not None
    assert run.status == "building"


def test_resume_codex_worker_pipeline_creates_repair_workers_for_blocked_review(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id = "99999999-9999-9999-9999-999999999999"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="完成家长端闭环",
                status="failed",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        for sequence, role, status, depends_on, summary in [
            (1, "backend_api_worker", "succeeded", [], "backend done"),
            (2, "admin_web_worker", "succeeded", ["backend_api_worker"], "admin done"),
            (
                3,
                "integration_review_worker",
                "failed",
                ["backend_api_worker", "admin_web_worker"],
                "STATUS: blocked\n\n后台接口域和上传契约没有闭环。",
            ),
        ]:
            session.add(
                CodexWorkerTask(
                    id=f"worker-{sequence}",
                    run_id=run_id,
                    sequence=sequence,
                    role=role,
                    stage="integration_review" if "review" in role else "implementation",
                    status=status,
                    objective=f"{role} objective",
                    allowed_paths_json=["**"],
                    depends_on_json=depends_on,
                    worktree_path=str(worktree_path),
                    thread_id=f"thread-{role}",
                    last_summary=summary,
                )
            )
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    assert result["worker_execution_count"] == 2
    assert result["auto_repair_created"] is True
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        run = session.get(WorkflowRun, run_id)

    assert [task.role for task in tasks] == [
        "backend_api_worker",
        "admin_web_worker",
        "integration_review_worker",
        "closed_loop_fix_worker",
        "post_repair_integration_review_worker",
    ]
    assert [task.status for task in tasks] == [
        "succeeded",
        "succeeded",
        "cancelled",
        "succeeded",
        "succeeded",
    ]
    assert "后台接口域和上传契约没有闭环" in str(tasks[3].objective)
    assert tasks[4].depends_on_json == ["closed_loop_fix_worker"]
    assert run is not None
    assert run.status == "building"


def test_resume_codex_worker_pipeline_creates_build_repair_after_blocked_fix(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="完成家长端闭环",
                status="failed",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        rows = [
            (
                1,
                "backend_api_worker",
                "implementation",
                "succeeded",
                [],
                "STATUS: succeeded\n\nbackend done",
            ),
            (
                2,
                "admin_web_worker",
                "implementation",
                "succeeded",
                ["backend_api_worker"],
                "STATUS: succeeded\n\nadmin done",
            ),
            (
                3,
                "integration_review_worker",
                "integration_review",
                "cancelled",
                ["backend_api_worker", "admin_web_worker"],
                "STATUS: blocked\n\n后台接口域和上传契约没有闭环。\n\n已由自动闭环修复链路接管。",
            ),
            (
                4,
                "closed_loop_fix_worker",
                "implementation",
                "failed",
                ["backend_api_worker", "admin_web_worker"],
                "STATUS: blocked\n\napi 缺少 typescript，admin-web 缺少 .vue 模块声明，无法完成完整构建验证。",
            ),
            (
                5,
                "post_repair_integration_review_worker",
                "verification",
                "planned",
                ["closed_loop_fix_worker"],
                "等待自动复审闭环修复结果",
            ),
        ]
        for sequence, role, stage, status, depends_on, summary in rows:
            session.add(
                CodexWorkerTask(
                    id=f"worker-{sequence}",
                    run_id=run_id,
                    sequence=sequence,
                    role=role,
                    stage=stage,
                    status=status,
                    objective=f"{role} objective",
                    allowed_paths_json=["**"],
                    depends_on_json=depends_on,
                    worktree_path=str(worktree_path),
                    thread_id=f"thread-{role}" if status in {"succeeded", "failed"} else None,
                    last_summary=summary,
                )
            )
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    assert result["worker_execution_count"] == 2
    assert result["auto_repair_created"] is True
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        run = session.get(WorkflowRun, run_id)

    assert [task.role for task in tasks] == [
        "backend_api_worker",
        "admin_web_worker",
        "integration_review_worker",
        "closed_loop_fix_worker",
        "post_repair_integration_review_worker",
        "build_verification_repair_worker",
        "post_build_repair_integration_review_worker",
    ]
    assert [task.status for task in tasks] == [
        "succeeded",
        "succeeded",
        "cancelled",
        "cancelled",
        "cancelled",
        "succeeded",
        "succeeded",
    ]
    assert "typescript" in str(tasks[5].objective)
    assert tasks[6].depends_on_json == ["build_verification_repair_worker"]
    assert run is not None
    assert run.status == "building"


def test_resume_codex_worker_pipeline_releases_environment_limited_build_repair(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="完成家长端闭环",
                status="failed",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        rows = [
            (
                1,
                "backend_api_worker",
                "implementation",
                "succeeded",
                [],
                "STATUS: succeeded\n\nbackend done",
            ),
            (
                2,
                "build_verification_repair_worker",
                "verification_repair",
                "failed",
                ["backend_api_worker"],
                "\n".join(
                    [
                        "STATUS: blocked",
                        "",
                        "已把本地验证链路收敛到可复现的脚本层。",
                        "",
                        "本轮修复点：补齐 typecheck/verify 脚本。",
                        "",
                        "验证结果：",
                        "- `cd api && npm run verify` 通过。",
                        "- `node scripts/run-local-tsc.mjs shared-contracts/tsconfig.json shared-contracts` 退出码 `0`。",
                        "",
                        "剩余阻塞：",
                        "- `api` 完整 Nest 构建还没法在当前沙箱闭环，因为 `api/node_modules` 不存在。",
                        "下一步是：`cd api && npm install && npm run verify:build`",
                    ]
                ),
            ),
            (
                3,
                "post_build_repair_integration_review_worker",
                "verification",
                "planned",
                ["build_verification_repair_worker"],
                "等待自动复审构建复验修复结果",
            ),
        ]
        for sequence, role, stage, status, depends_on, summary in rows:
            session.add(
                CodexWorkerTask(
                    id=f"worker-env-{sequence}",
                    run_id=run_id,
                    sequence=sequence,
                    role=role,
                    stage=stage,
                    status=status,
                    objective=f"{role} objective",
                    allowed_paths_json=["**"],
                    depends_on_json=depends_on,
                    worktree_path=str(worktree_path),
                    thread_id=f"thread-{role}" if status in {"succeeded", "failed"} else None,
                    last_summary=summary,
                )
            )
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    assert result["worker_execution_count"] == 1
    assert result["auto_repair_created"] is True
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        run = session.get(WorkflowRun, run_id)

    assert [task.status for task in tasks] == ["succeeded", "succeeded", "succeeded"]
    assert "外部环境前置" in str(tasks[1].last_summary)
    assert "Dry-run worker completed" in str(tasks[2].last_summary)
    assert run is not None
    assert run.status == "building"


def test_resume_codex_worker_pipeline_creates_followup_after_failed_post_build_review(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id = "cccccccc-cccc-cccc-cccc-cccccccccccc"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="完成家长端闭环",
                status="failed",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        rows = [
            (
                1,
                "backend_api_worker",
                "implementation",
                "succeeded",
                [],
                "STATUS: succeeded\n\nbackend done",
            ),
            (
                2,
                "closed_loop_fix_worker",
                "implementation",
                "cancelled",
                ["backend_api_worker"],
                "STATUS: blocked\n\n已由构建复验修复链路接管。",
            ),
            (
                3,
                "build_verification_repair_worker",
                "verification_repair",
                "succeeded",
                ["closed_loop_fix_worker"],
                "STATUS: blocked\n\n平台判定：代码层验证链路已收敛，剩余阻塞属于外部环境前置。",
            ),
            (
                4,
                "post_build_repair_integration_review_worker",
                "verification",
                "failed",
                ["build_verification_repair_worker"],
                "\n".join(
                    [
                        "STATUS: failed",
                        "",
                        "api npm run build failed with `nest: not found`.",
                        "api/openapi.json missing /uploads/policy and /api/auth/login.",
                        "docker compose cannot validate because .env.parent-platform is missing.",
                    ]
                ),
            ),
        ]
        for sequence, role, stage, status, depends_on, summary in rows:
            session.add(
                CodexWorkerTask(
                    id=f"worker-post-build-{sequence}",
                    run_id=run_id,
                    sequence=sequence,
                    role=role,
                    stage=stage,
                    status=status,
                    objective=f"{role} objective",
                    allowed_paths_json=["**"],
                    depends_on_json=depends_on,
                    worktree_path=str(worktree_path),
                    thread_id=f"thread-{role}" if status in {"succeeded", "failed"} else None,
                    last_summary=summary,
                )
            )
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    assert result["worker_execution_count"] == 2
    assert result["auto_repair_created"] is True
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        run = session.get(WorkflowRun, run_id)

    assert [task.role for task in tasks] == [
        "backend_api_worker",
        "closed_loop_fix_worker",
        "build_verification_repair_worker",
        "post_build_repair_integration_review_worker",
        "final_closure_fix_worker_1",
        "final_closure_review_worker_1",
    ]
    assert [task.status for task in tasks] == [
        "succeeded",
        "cancelled",
        "succeeded",
        "cancelled",
        "succeeded",
        "succeeded",
    ]
    assert "nest: not found" in str(tasks[4].objective)
    assert "OpenAPI" in str(tasks[4].objective)
    assert tasks[5].depends_on_json == ["final_closure_fix_worker_1"]
    assert run is not None
    assert run.status == "building"


def test_resume_codex_worker_pipeline_creates_followup_after_failed_final_closure_fix(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id = "dddddddd-dddd-dddd-dddd-dddddddddddd"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="完成家长端闭环",
                status="failed",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        rows = [
            (
                1,
                "backend_api_worker",
                "implementation",
                "succeeded",
                [],
                "STATUS: succeeded\n\nbackend done",
            ),
            (
                2,
                "build_verification_repair_worker",
                "verification_repair",
                "succeeded",
                ["backend_api_worker"],
                "STATUS: succeeded\n\nbuild repair done",
            ),
            (
                3,
                "post_build_repair_integration_review_worker",
                "verification",
                "cancelled",
                ["build_verification_repair_worker"],
                "STATUS: failed\n\n已由最终闭环修复链路第 1 轮接管。",
            ),
            (
                4,
                "final_closure_fix_worker_1",
                "implementation",
                "failed",
                ["backend_api_worker", "build_verification_repair_worker"],
                "\n".join(
                    [
                        "STATUS: blocked",
                        "",
                        "已经修复 API build 和 OpenAPI。",
                        "剩余阻塞：admin-web 在 WSL /mnt/d 下 `timeout 420s pnpm run build` 卡住。",
                        "进程 wchan 显示 p9_client_rpc，之前还出现 EROFS: read-only file system。",
                    ]
                ),
            ),
            (
                5,
                "final_closure_review_worker_1",
                "verification",
                "planned",
                ["final_closure_fix_worker_1"],
                "等待自动复审最终闭环修复结果",
            ),
        ]
        for sequence, role, stage, status, depends_on, summary in rows:
            session.add(
                CodexWorkerTask(
                    id=f"worker-final-fix-{sequence}",
                    run_id=run_id,
                    sequence=sequence,
                    role=role,
                    stage=stage,
                    status=status,
                    objective=f"{role} objective",
                    allowed_paths_json=["**"],
                    depends_on_json=depends_on,
                    worktree_path=str(worktree_path),
                    thread_id=f"thread-{role}" if status in {"succeeded", "failed"} else None,
                    last_summary=summary,
                )
            )
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    assert result["worker_execution_count"] == 2
    assert result["auto_repair_created"] is True
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        run = session.get(WorkflowRun, run_id)

    assert [task.role for task in tasks] == [
        "backend_api_worker",
        "build_verification_repair_worker",
        "post_build_repair_integration_review_worker",
        "final_closure_fix_worker_1",
        "final_closure_review_worker_1",
        "final_closure_fix_worker_2",
        "final_closure_review_worker_2",
    ]
    assert [task.status for task in tasks] == [
        "succeeded",
        "succeeded",
        "cancelled",
        "cancelled",
        "cancelled",
        "succeeded",
        "succeeded",
    ]
    assert "p9_client_rpc" in str(tasks[5].objective)
    assert "EROFS" in str(tasks[5].objective)
    assert tasks[6].depends_on_json == ["final_closure_fix_worker_2"]
    assert run is not None
    assert run.status == "building"


def test_resume_codex_worker_pipeline_releases_final_closure_lockfile_blocker_when_lockfiles_exist(
    monkeypatch, tmp_path
):
    _configure(monkeypatch, tmp_path, dry_run="true")
    run_id = "edededed-eded-eded-eded-edededededed"
    worktree_path = tmp_path / "worktree"
    (worktree_path / "api").mkdir(parents=True)
    (worktree_path / "worker").mkdir(parents=True)
    (worktree_path / "api" / "package-lock.json").write_text('{"lockfileVersion":3}\n', encoding="utf-8")
    (worktree_path / "worker" / "package-lock.json").write_text('{"lockfileVersion":3}\n', encoding="utf-8")
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="继续最终闭环修复",
                status="failed",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        session.add(
            CodexWorkerTask(
                id="worker-final-fix-lockfile",
                run_id=run_id,
                sequence=1,
                role="final_closure_fix_worker_3",
                stage="implementation",
                status="failed",
                objective="继续修复最终闭环复核发现的问题",
                allowed_paths_json=["**"],
                depends_on_json=[],
                worktree_path=str(worktree_path),
                thread_id="thread-final-lockfile",
                last_summary=(
                    "STATUS: blocked\n\n"
                    "剩余唯一 blocker 是 api/package-lock.json 与 worker/package-lock.json "
                    "无法在当前受限 npm registry 环境生成。\n"
                ),
            )
        )
        session.add(
            CodexWorkerTask(
                id="worker-final-review-lockfile",
                run_id=run_id,
                sequence=2,
                role="final_closure_review_worker_3",
                stage="verification",
                status="planned",
                objective="复查 final_closure_fix_worker_3 是否已经解决上一轮最终复核失败项",
                allowed_paths_json=["**"],
                depends_on_json=["final_closure_fix_worker_3"],
                worktree_path=str(worktree_path),
                thread_id=None,
                last_summary="等待自动复审最终闭环修复结果",
            )
        )
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    assert result["worker_execution_count"] == 1
    assert result["auto_repair_created"] is True
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        run = session.get(WorkflowRun, run_id)

    assert [task.role for task in tasks] == [
        "final_closure_fix_worker_3",
        "final_closure_review_worker_3",
    ]
    assert [task.status for task in tasks] == ["succeeded", "succeeded"]
    assert "锁文件已存在" in str(tasks[0].last_summary)
    assert run is not None
    assert run.status == "building"


def test_resume_codex_worker_pipeline_creates_followup_after_stale_running_final_closure_fix(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run="true")
    monkeypatch.setenv("CODEX_WORKER_STALE_SECONDS", "60")
    reset_settings_cache()
    run_id = "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    stale_updated_at = datetime.now(UTC) - timedelta(minutes=10)
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="完成家长端闭环",
                status="worker_executing",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        rows = [
            (
                1,
                "backend_api_worker",
                "implementation",
                "succeeded",
                [],
                "STATUS: succeeded\n\nbackend done",
            ),
            (
                2,
                "build_verification_repair_worker",
                "verification_repair",
                "succeeded",
                ["backend_api_worker"],
                "STATUS: succeeded\n\nbuild repair done",
            ),
            (
                3,
                "final_closure_fix_worker_1",
                "implementation",
                "running",
                ["backend_api_worker", "build_verification_repair_worker"],
                "正在执行 admin-web build，vue-tsc 疑似卡住",
            ),
            (
                4,
                "final_closure_review_worker_1",
                "verification",
                "planned",
                ["final_closure_fix_worker_1"],
                "等待自动复审最终闭环修复结果",
            ),
        ]
        for sequence, role, stage, status, depends_on, summary in rows:
            task = CodexWorkerTask(
                id=f"worker-stale-final-{sequence}",
                run_id=run_id,
                sequence=sequence,
                role=role,
                stage=stage,
                status=status,
                objective=f"{role} objective",
                allowed_paths_json=["**"],
                depends_on_json=depends_on,
                worktree_path=str(worktree_path) if status != "planned" else None,
                thread_id=f"thread-{role}" if status in {"succeeded", "running"} else None,
                last_summary=summary,
            )
            if status == "running":
                task.updated_at = stale_updated_at
            session.add(task)
        session.commit()

    result = resume_codex_worker_pipeline(run_id)

    assert result["status"] == "succeeded"
    assert result["worker_execution_count"] == 2
    assert result["auto_repair_created"] is True
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )

    assert [task.role for task in tasks] == [
        "backend_api_worker",
        "build_verification_repair_worker",
        "final_closure_fix_worker_1",
        "final_closure_review_worker_1",
        "final_closure_fix_worker_2",
        "final_closure_review_worker_2",
    ]
    assert [task.status for task in tasks] == [
        "succeeded",
        "succeeded",
        "cancelled",
        "cancelled",
        "succeeded",
        "succeeded",
    ]
    assert "stale" in str(tasks[4].objective).lower()
    assert "vue-tsc" in str(tasks[4].objective)


@pytest.mark.asyncio
async def test_continue_worker_requires_existing_thread(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id, worker_id, _worktree_path = _seed_worker(tmp_path)
    with Session(get_engine()) as session:
        task = session.get(CodexWorkerTask, worker_id)
        assert task is not None
        task.thread_id = None
        session.commit()

    import app.api.runs as runs_module

    importlib.reload(runs_module)
    with Session(get_engine(), expire_on_commit=False) as db:
        with pytest.raises(HTTPException) as exc_info:
            await runs_module.continue_worker(
                run_id,
                worker_id,
                runs_module.WorkerContinueRequest(instruction="继续补充说明"),
                db,
            )

    assert exc_info.value.status_code == 409
    assert "thread_id" in exc_info.value.detail
