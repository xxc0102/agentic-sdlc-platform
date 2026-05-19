from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.models import Artifact, CodexCall, CodexWorkerTask, WorkflowRun, WorkflowStep
from app.db.session import get_engine, init_db, reset_engine_for_tests
from app.runners.codex_exec import CodexExecResult
from app.runners.command_runner import CommandResult
from app.workflows import activities
from app.workflows.activities import (
    finalize_codex_worker_tasks,
    generate_worker_plan,
    run_codex_worker_task,
    run_codex_worker_tasks,
)
from app.workflows.worker_plan import (
    build_fallback_worker_plan,
    build_worker_execution_layers,
    parse_worker_plan_response,
)


def _configure(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("CODEX_DRY_RUN", "true")
    reset_settings_cache()
    reset_engine_for_tests()
    init_db()


def test_fallback_worker_plan_splits_full_stack_work_into_roles():
    plan = build_fallback_worker_plan(
        "做一个带登录权限、React 前端、FastAPI 后端、Postgres 数据库和 Docker 一键启动的 SaaS 项目"
    )

    roles = [worker["role"] for worker in plan["workers"]]

    assert roles == [
        "frontend_worker",
        "backend_worker",
        "data_worker",
        "infra_docs_worker",
        "integration_review_worker",
    ]
    assert "app/ui/**" in plan["workers"][0]["allowed_paths"]
    assert "app/api/**" in plan["workers"][1]["allowed_paths"]
    assert "app/db/**" in plan["workers"][2]["allowed_paths"]
    assert "docker-compose.yml" in plan["workers"][3]["allowed_paths"]
    assert plan["workers"][-1]["depends_on"] == [
        "frontend_worker",
        "backend_worker",
        "data_worker",
        "infra_docs_worker",
    ]


def test_parse_worker_plan_response_accepts_markdown_json_block():
    parsed = parse_worker_plan_response(
        """
        下面是计划：
        ```json
        {
          "manager_summary": "拆成两个 worker。",
          "workers": [
            {
              "role": "backend_worker",
              "stage": "implementation",
              "objective": "实现 API",
              "allowed_paths": ["app/api/**"],
              "depends_on": []
            }
          ]
        }
        ```
        """
    )

    assert parsed["manager_summary"] == "拆成两个 worker。"
    assert parsed["workers"][0]["role"] == "backend_worker"
    assert parsed["workers"][0]["allowed_paths"] == ["app/api/**"]


def test_generate_worker_plan_writes_artifacts_and_worker_tasks(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id = "44444444-4444-4444-4444-444444444444"
    requirement = "做一个带登录、React 前端、FastAPI 后端、Postgres 和 Docker 的 SaaS 项目"
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement=requirement,
                status="planning",
                project_path=str(tmp_path / "target"),
            )
        )
        session.commit()

    result = generate_worker_plan(
        {
            "run_id": run_id,
            "requirement": requirement,
            "project_path": str(tmp_path / "target"),
        }
    )

    worker_plan_path = Path(result["worker_plan_path"])
    worker_plan_markdown_path = Path(result["worker_plan_markdown_path"])
    plan_payload = json.loads(worker_plan_path.read_text(encoding="utf-8"))

    assert worker_plan_path.exists()
    assert worker_plan_markdown_path.exists()
    assert plan_payload["source"] == "deterministic_dry_run"
    assert len(plan_payload["workers"]) == 5
    assert len(result["worker_tasks"]) == 5
    assert result["worker_tasks"][0]["id"]
    assert result["worker_tasks"][0]["sequence"] == 1
    assert result["worker_tasks"][0]["role"] == "frontend_worker"

    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        steps = session.query(WorkflowStep).filter(WorkflowStep.run_id == run_id).all()
        artifacts = session.query(Artifact).filter(Artifact.run_id == run_id).all()

    assert [task.role for task in tasks] == [
        "frontend_worker",
        "backend_worker",
        "data_worker",
        "infra_docs_worker",
        "integration_review_worker",
    ]
    assert all(task.status == "planned" for task in tasks)
    assert tasks[0].allowed_paths_json == ["app/ui/**", "frontend/**", "web/**", "src/**/*.tsx", "src/**/*.jsx"]
    assert tasks[-1].depends_on_json == [
        "frontend_worker",
        "backend_worker",
        "data_worker",
        "infra_docs_worker",
    ]
    assert any(step.name == "worker_plan_generation" for step in steps)
    assert any(artifact.kind == "worker_plan" and artifact.path == str(worker_plan_path) for artifact in artifacts)


def test_single_codex_worker_activity_dry_run_records_one_worker(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id = "45454545-4545-4545-4545-454545454545"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="实现前端",
                status="implementing",
                project_path=str(tmp_path / "target"),
                worktree_path=str(worktree_path),
            )
        )
        session.add(
            CodexWorkerTask(
                id="worker-single-1",
                run_id=run_id,
                sequence=1,
                role="frontend_worker",
                stage="implementation",
                status="planned",
                objective="frontend objective",
                allowed_paths_json=["README.md"],
                depends_on_json=[],
            )
        )
        session.commit()

    result = run_codex_worker_task(
        {
            "run_id": run_id,
            "requirement": "实现前端",
            "worktree_path": str(worktree_path),
            "worker": {
                "id": "worker-single-1",
                "sequence": 1,
                "role": "frontend_worker",
                "stage": "implementation",
                "objective": "frontend objective",
                "allowed_paths": ["README.md"],
                "depends_on": [],
            },
        }
    )

    assert result["role"] == "frontend_worker"
    assert result["status"] == "succeeded"
    with Session(get_engine()) as session:
        task = session.get(CodexWorkerTask, "worker-single-1")
        calls = session.query(CodexCall).filter(CodexCall.run_id == run_id).all()

    assert task is not None
    assert task.status == "succeeded"
    assert task.last_summary and "Dry-run worker completed" in task.last_summary
    assert [call.mode for call in calls] == ["worker_dry_run"]


def test_finalize_codex_worker_tasks_writes_aggregate(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id = "46464646-4646-4646-4646-464646464646"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="聚合 worker",
                status="worker_executing",
                project_path=str(tmp_path / "target"),
                worktree_path=str(worktree_path),
            )
        )
        session.commit()

    result = finalize_codex_worker_tasks(
        {
            "run_id": run_id,
            "worktree_path": str(worktree_path),
            "worker_results": [
                {
                    "task_id": "worker-1",
                    "sequence": 1,
                    "role": "frontend_worker",
                    "status": "succeeded",
                    "exit_code": 0,
                    "thread_id": None,
                    "output_path": str(tmp_path / "worker-output.md"),
                    "json_log_path": str(tmp_path / "worker-events.jsonl"),
                    "stderr_path": str(tmp_path / "worker-stderr.log"),
                    "prompt_path": None,
                    "session_path": str(tmp_path / "worker-session.json"),
                    "cwd": str(worktree_path),
                    "changed_files": ["README.md"],
                    "summary": "frontend done",
                    "mode": "worker_dry_run",
                }
            ],
            "worker_execution_layers": [["frontend_worker"]],
        }
    )

    assert result["worker_execution_count"] == 1
    assert result["changed_files"] == ["README.md"]
    aggregate_output = tmp_path / "artifacts" / run_id / "codex" / "implementation-output.md"
    assert "frontend_worker" in aggregate_output.read_text(encoding="utf-8")


def test_worker_execution_layers_group_independent_workers_before_dependencies():
    workers = [
        {"role": "frontend_worker", "depends_on": []},
        {"role": "backend_worker", "depends_on": []},
        {"role": "integration_review_worker", "depends_on": ["frontend_worker", "backend_worker"]},
    ]

    layers = build_worker_execution_layers(workers)

    assert layers == [
        ["frontend_worker", "backend_worker"],
        ["integration_review_worker"],
    ]


def test_run_codex_worker_tasks_dry_run_executes_all_tasks_and_writes_aggregate(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id = "55555555-5555-5555-5555-555555555555"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="实现前后端并集成",
                status="implementing",
                project_path=str(tmp_path / "target"),
                worktree_path=str(worktree_path),
            )
        )
        for sequence, role, depends_on in [
            (1, "frontend_worker", []),
            (2, "backend_worker", []),
            (3, "integration_review_worker", ["frontend_worker", "backend_worker"]),
        ]:
            session.add(
                CodexWorkerTask(
                    id=f"worker-{sequence}",
                    run_id=run_id,
                    sequence=sequence,
                    role=role,
                    stage="implementation",
                    status="planned",
                    objective=f"{role} objective",
                    allowed_paths_json=["README.md"],
                    depends_on_json=depends_on,
                )
            )
        session.commit()

    result = run_codex_worker_tasks(
        {
            "run_id": run_id,
            "requirement": "实现前后端并集成",
            "worktree_path": str(worktree_path),
        }
    )

    assert result["worker_execution_count"] == 3
    assert result["changed_files"] == []
    aggregate_output = tmp_path / "artifacts" / run_id / "codex" / "implementation-output.md"
    aggregate_jsonl = tmp_path / "artifacts" / run_id / "codex" / "implementation.jsonl"
    assert "frontend_worker" in aggregate_output.read_text(encoding="utf-8")
    assert "integration_review_worker" in aggregate_jsonl.read_text(encoding="utf-8")

    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        calls = session.query(CodexCall).filter(CodexCall.run_id == run_id).all()
        steps = session.query(WorkflowStep).filter(WorkflowStep.run_id == run_id).all()

    assert [task.status for task in tasks] == ["succeeded", "succeeded", "succeeded"]
    assert all(task.worktree_path == str(worktree_path) for task in tasks)
    assert all(task.last_summary and "Dry-run" in task.last_summary for task in tasks)
    assert {call.mode for call in calls} == {"worker_dry_run", "worker_pipeline"}
    assert any(step.name == "worker_implementation" for step in steps)


def test_run_codex_worker_tasks_records_real_worker_thread_ids(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    monkeypatch.setenv("CODEX_DRY_RUN", "false")
    monkeypatch.setenv("CODEX_SESSION_MODE", "fresh")
    reset_settings_cache()
    run_id = "66666666-6666-6666-6666-666666666666"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()

    class FakeCodexExecRunner:
        def run(self, request):
            role = request.output_last_message_path.parent.name.split("-", 1)[1]
            thread_id = f"thread-{role}"
            request.output_last_message_path.write_text(f"{role} done\n", encoding="utf-8")
            request.json_log_path.write_text(
                "\n".join(
                    [
                        json.dumps({"type": "thread.started", "thread_id": thread_id}),
                        json.dumps(
                            {
                                "type": "item.completed",
                                "item": {
                                    "type": "file_change",
                                    "changes": [
                                        {
                                            "path": str(request.cwd / f"{role}.txt"),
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
                    command=["codex", "exec"],
                    cwd=request.cwd,
                    exit_code=0,
                    stdout_path=request.json_log_path,
                    stderr_path=request.stderr_path,
                ),
                output_last_message_path=request.output_last_message_path,
                json_log_path=request.json_log_path,
            )

    monkeypatch.setattr(activities, "CodexExecRunner", FakeCodexExecRunner)
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="真实多 worker",
                status="implementing",
                project_path=str(tmp_path / "target"),
                worktree_path=str(worktree_path),
            )
        )
        for sequence, role in [(1, "frontend_worker"), (2, "backend_worker")]:
            session.add(
                CodexWorkerTask(
                    id=f"worker-real-{sequence}",
                    run_id=run_id,
                    sequence=sequence,
                    role=role,
                    stage="implementation",
                    status="planned",
                    objective=f"{role} objective",
                    allowed_paths_json=["README.md"],
                    depends_on_json=[],
                )
            )
        session.commit()

    result = run_codex_worker_tasks(
        {
            "run_id": run_id,
            "requirement": "真实多 worker",
            "worktree_path": str(worktree_path),
        }
    )

    assert sorted(result["changed_files"]) == ["backend_worker.txt", "frontend_worker.txt"]
    with Session(get_engine()) as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        worker_calls = (
            session.query(CodexCall)
            .filter(CodexCall.run_id == run_id, CodexCall.mode == "worker_exec")
            .order_by(CodexCall.thread_id)
            .all()
        )

    assert [task.thread_id for task in tasks] == ["thread-frontend_worker", "thread-backend_worker"]
    assert [call.thread_id for call in worker_calls] == ["thread-backend_worker", "thread-frontend_worker"]


def test_run_codex_worker_tasks_fails_when_worker_reports_blocker(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    monkeypatch.setenv("CODEX_DRY_RUN", "false")
    reset_settings_cache()
    run_id = "67676767-6767-6767-6767-676767676767"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()

    class FakeCodexExecRunner:
        def run(self, request):
            request.output_last_message_path.write_text(
                "未做代码修改。当前被路径约束阻塞：apps/admin 不存在。\n",
                encoding="utf-8",
            )
            request.json_log_path.write_text(
                json.dumps({"type": "thread.started", "thread_id": "thread-admin"}) + "\n",
                encoding="utf-8",
            )
            request.stderr_path.write_text("", encoding="utf-8")
            return CodexExecResult(
                command_result=CommandResult(
                    command=["codex", "exec"],
                    cwd=request.cwd,
                    exit_code=0,
                    stdout_path=request.json_log_path,
                    stderr_path=request.stderr_path,
                ),
                output_last_message_path=request.output_last_message_path,
                json_log_path=request.json_log_path,
            )

    monkeypatch.setattr(activities, "CodexExecRunner", FakeCodexExecRunner)
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="实现管理后台",
                status="implementing",
                project_path=str(tmp_path / "target"),
                worktree_path=str(worktree_path),
            )
        )
        session.add(
            CodexWorkerTask(
                id="worker-admin",
                run_id=run_id,
                sequence=1,
                role="admin_frontend_worker",
                stage="implementation",
                status="planned",
                objective="实现 Vue 管理后台",
                allowed_paths_json=["projects/tutor-platform/apps/admin/**"],
                depends_on_json=[],
            )
        )
        session.commit()

    try:
        run_codex_worker_tasks(
            {
                "run_id": run_id,
                "requirement": "实现管理后台",
                "worktree_path": str(worktree_path),
            }
        )
    except RuntimeError as exc:
        assert "admin_frontend_worker" in str(exc)
    else:
        raise AssertionError("blocked worker should fail the worker pipeline")

    with Session(get_engine()) as session:
        task = session.get(CodexWorkerTask, "worker-admin")
        assert task is not None
        assert task.status == "failed"
