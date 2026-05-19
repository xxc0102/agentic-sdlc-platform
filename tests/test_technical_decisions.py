from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.models import CodexCall, WorkflowRun, WorkflowStep
from app.db.session import get_engine, init_db, reset_engine_for_tests
from app.runners.codex_exec import CodexExecResult
from app.runners.command_runner import CommandResult
from app.workflows import activities
from app.workflows.activities import generate_technical_decisions
from app.workflows.technical_decisions import build_technical_decisions_markdown


def _configure(monkeypatch, tmp_path: Path, dry_run: bool = True) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("CODEX_DRY_RUN", "true" if dry_run else "false")
    monkeypatch.setenv("CODEX_MODEL", "gpt-5.4")
    monkeypatch.setenv("CODEX_SANDBOX", "workspace-write")
    reset_settings_cache()
    reset_engine_for_tests()
    init_db()


def test_technical_decisions_markdown_contains_default_high_standard_choices():
    markdown = build_technical_decisions_markdown("做一个 CRM 系统")

    assert "# Technical Decisions" in markdown
    assert "做一个 CRM 系统" in markdown
    assert "轻量多租户" in markdown
    assert "登录 + RBAC" in markdown
    assert "Vue 3 + Vite + TypeScript" in markdown
    assert "Spring Boot 3" in markdown
    assert "PostgreSQL" in markdown
    assert "全量 Docker Compose" in markdown
    assert "请确认以上技术方案" in markdown


def test_technical_decisions_markdown_records_feedback():
    markdown = build_technical_decisions_markdown(
        "做一个 AI 工具",
        feedback="后端改成 FastAPI，数据库用 PostgreSQL。",
    )

    assert "## Revision Feedback" in markdown
    assert "后端改成 FastAPI" in markdown


def test_generate_technical_decisions_uses_codex_advisor_when_not_dry_run(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, dry_run=False)
    run_id = "77777777-7777-7777-7777-777777777777"
    project_path = tmp_path / "target"
    project_path.mkdir()

    class FakeCodexExecRunner:
        def run(self, request):
            assert request.cwd == project_path
            assert "You are the technical advisor Codex agent" in request.prompt
            assert "只输出技术方案" in request.prompt
            request.output_last_message_path.write_text(
                "# Technical Decisions\n\n## Codex Advisor Proposal\n\n建议使用 FastAPI + PostgreSQL。\n",
                encoding="utf-8",
            )
            request.json_log_path.write_text(
                '{"type":"thread.started","thread_id":"technical-thread-1"}\n',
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
                requirement="做一个点餐系统",
                status="intake",
                project_path=str(project_path),
            )
        )
        session.commit()

    result = generate_technical_decisions(
        {
            "run_id": run_id,
            "requirement": "做一个点餐系统",
            "project_path": str(project_path),
            "technical_feedback": "希望技术顾问比较 FastAPI 和 Spring Boot。",
        }
    )

    technical_path = Path(result["technical_decisions_path"])
    assert "Codex Advisor Proposal" in technical_path.read_text(encoding="utf-8")
    assert result["technical_advisor_thread_id"] == "technical-thread-1"
    assert result["technical_decisions_source"] == "codex_technical_advisor"

    with Session(get_engine()) as session:
        calls = session.query(CodexCall).filter(CodexCall.run_id == run_id).all()
        steps = session.query(WorkflowStep).filter(WorkflowStep.run_id == run_id).all()

    assert [call.mode for call in calls] == ["technical_advisor"]
    assert calls[0].thread_id == "technical-thread-1"
    assert calls[0].output_path == str(technical_path)
    assert any(step.name == "technical_decisions_generation" for step in steps)
