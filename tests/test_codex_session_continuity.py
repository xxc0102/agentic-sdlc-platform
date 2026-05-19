from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.models import CodexCall, WorkflowRun
from app.db.session import get_engine, init_db, reset_engine_for_tests
from app.runners.codex_exec import CodexExecResult
from app.runners.command_runner import CommandResult
from app.workflows import activities


def _configure_runtime(monkeypatch, tmp_path, session_mode: str = "resume") -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("START_TEMPORAL_WORKFLOWS", "false")
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("CODEX_DRY_RUN", "false")
    monkeypatch.setenv("CODEX_SESSION_MODE", session_mode)
    reset_settings_cache()
    reset_engine_for_tests()
    init_db()


def _write_previous_codex_jsonl(artifacts_root: Path, run_id: str, thread_id: str) -> None:
    codex_dir = artifacts_root / run_id / "codex"
    codex_dir.mkdir(parents=True)
    (codex_dir / "implementation.jsonl").write_text(
        json.dumps({"type": "thread.started", "thread_id": thread_id}) + "\n",
        encoding="utf-8",
    )


def test_prepare_worktree_reuses_previous_real_codex_session_worktree(monkeypatch, tmp_path):
    _configure_runtime(monkeypatch, tmp_path, session_mode="resume")
    previous_run_id = "11111111-1111-1111-1111-111111111111"
    next_run_id = "22222222-2222-2222-2222-222222222222"
    thread_id = "019e1f6c-ecde-7372-8309-70cf02cc8f4a"
    project_path = (tmp_path / "project").resolve()
    previous_worktree = tmp_path / "worktrees" / "previous"
    previous_worktree.mkdir(parents=True)
    _write_previous_codex_jsonl(tmp_path / "artifacts", previous_run_id, thread_id)

    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=previous_run_id,
                temporal_workflow_id=f"sdlc-{previous_run_id}",
                requirement="上一轮任务",
                status="completed",
                project_path=str(project_path),
                worktree_path=str(previous_worktree),
                branch_name="agentic/previous/task",
            )
        )
        session.add(
            CodexCall(
                id="codex-prev",
                run_id=previous_run_id,
                mode="exec",
                cwd=str(previous_worktree),
                model="gpt-5.4",
                sandbox="workspace-write",
                exit_code=0,
                thread_id=None,
                output_path=str(tmp_path / "artifacts" / previous_run_id / "codex" / "out.md"),
                changed_files_json=[],
            )
        )
        session.add(
            WorkflowRun(
                id=next_run_id,
                temporal_workflow_id=f"sdlc-{next_run_id}",
                requirement="继续上一轮任务",
                status="planning",
                project_path=str(project_path),
            )
        )
        session.commit()

    result = activities.prepare_worktree(
        {
            "run_id": next_run_id,
            "requirement": "继续上一轮任务",
            "project_path": str(project_path),
        }
    )

    assert result["worktree_path"] == str(previous_worktree)
    assert result["branch_name"] == "agentic/previous/task"
    assert result["codex_session_mode"] == "resume"
    assert result["codex_resume_thread_id"] == thread_id
    assert result["codex_resume_source_run_id"] == previous_run_id


def test_prepare_worktree_rejects_project_path_outside_allowlist(monkeypatch, tmp_path):
    _configure_runtime(monkeypatch, tmp_path, session_mode="fresh")
    monkeypatch.setenv("PROJECT_PATH_ALLOWLIST", str(tmp_path / "allowed"))
    reset_settings_cache()

    run_id = "23232323-2323-2323-2323-232323232323"
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="禁止越界目录",
                status="planning",
            )
        )
        session.commit()

    try:
        activities.prepare_worktree(
            {
                "run_id": run_id,
                "requirement": "禁止越界目录",
                "project_path": str(tmp_path / "outside"),
            }
        )
    except ValueError as exc:
        assert "project_path" in str(exc)
    else:  # pragma: no cover - red path
        raise AssertionError("expected prepare_worktree to reject disallowed project_path")


def test_run_codex_implementation_records_real_thread_id_and_session_metadata(monkeypatch, tmp_path):
    _configure_runtime(monkeypatch, tmp_path, session_mode="resume")
    run_id = "33333333-3333-3333-3333-333333333333"
    thread_id = "019e1f6c-ecde-7372-8309-70cf02cc8f4a"
    worktree_path = tmp_path / "worktree"
    worktree_path.mkdir()

    class FakeCodexExecRunner:
        def run(self, request):
            assert request.resume_thread_id == thread_id
            request.output_last_message_path.write_text("完成真实续用\n", encoding="utf-8")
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
                                            "path": str(request.cwd / "README.md"),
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
                    command=["codex", "exec", "resume", thread_id],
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
                requirement="继续任务",
                status="implementing",
                project_path=str(tmp_path / "project"),
                worktree_path=str(worktree_path),
            )
        )
        session.commit()

    result = activities.run_codex_implementation(
        {
            "run_id": run_id,
            "requirement": "继续任务",
            "worktree_path": str(worktree_path),
            "codex_session_mode": "resume",
            "codex_resume_thread_id": thread_id,
            "codex_resume_source_run_id": "source-run",
        }
    )

    assert result["codex_thread_id"] == thread_id
    assert result["codex_session_mode"] == "resume"
    assert result["changed_files"] == ["README.md"]
    with Session(get_engine()) as session:
        call = session.query(CodexCall).filter_by(run_id=run_id).one()
        assert call.thread_id == thread_id
        assert call.mode == "exec_resume"
        assert call.prompt_path is not None
        assert Path(call.prompt_path).exists()

    session_path = tmp_path / "artifacts" / run_id / "codex" / "session.json"
    session_data = json.loads(session_path.read_text(encoding="utf-8"))
    assert session_data["mode"] == "resume"
    assert session_data["thread_id"] == thread_id
    assert session_data["resumed_from_thread_id"] == thread_id
    assert session_data["resumed_from_run_id"] == "source-run"
    assert session_data["trace"]["run_id"] == run_id
    assert session_data["trace"]["thread_id"] == thread_id
