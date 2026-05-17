from __future__ import annotations

import importlib
import json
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
from app.workflows.activities import continue_codex_worker_task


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
            request.output_last_message_path.write_text("继续执行完成\n", encoding="utf-8")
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
        assert task.last_summary == "继续执行完成"
        call = session.query(CodexCall).filter_by(run_id=run_id, mode="worker_continue_resume").one()
        assert call.thread_id == "thread-backend"
        assert call.changed_files_json == ["docs/backend.md"]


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
            request.output_last_message_path.write_text("继续执行完成\n", encoding="utf-8")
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
