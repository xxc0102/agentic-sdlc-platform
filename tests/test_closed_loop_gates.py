from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.models import GateResult, WorkflowRun, WorkflowStep
from app.db.session import get_engine, init_db, reset_engine_for_tests
from app.runners.command_runner import CommandResult
from app.workflows import activities
from app.workflows.activities import run_acceptance_gate, run_build_gate, run_test_gate


def _configure(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("CODEX_DRY_RUN", "false")
    reset_settings_cache()
    reset_engine_for_tests()
    init_db()


def _create_run(run_id: str, worktree_path: Path) -> None:
    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="家教平台闭环",
                status="building",
                project_path=str(worktree_path),
                worktree_path=str(worktree_path),
            )
        )
        session.commit()


def _write_package(project_path: Path) -> None:
    project_path.mkdir(parents=True)
    (project_path / "package.json").write_text(
        json.dumps(
            {
                "packageManager": "pnpm@9.12.3",
                "scripts": {
                    "build": "node build.js",
                    "test": "node test.js",
                    "typecheck": "node typecheck.js",
                },
            }
        ),
        encoding="utf-8",
    )
    (project_path / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")


def test_build_gate_runs_real_target_project_commands(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id = "77777777-7777-7777-7777-777777777777"
    worktree_path = tmp_path / "worktree"
    target_path = worktree_path / "projects" / "tutor-platform"
    _write_package(target_path)
    _create_run(run_id, worktree_path)
    calls: list[list[str]] = []

    class FakeCommandRunner:
        def run(self, command, cwd, stdout_path, stderr_path, timeout_seconds=900):
            calls.append(list(command))
            Path(stdout_path).write_text("ok\n", encoding="utf-8")
            Path(stderr_path).write_text("", encoding="utf-8")
            return CommandResult(
                command=list(command),
                cwd=Path(cwd),
                exit_code=0,
                stdout_path=Path(stdout_path),
                stderr_path=Path(stderr_path),
            )

    monkeypatch.setattr(activities, "CommandRunner", FakeCommandRunner)

    result = run_build_gate(
        {
            "run_id": run_id,
            "worktree_path": str(worktree_path),
            "changed_files": ["projects/tutor-platform/package.json"],
        }
    )

    assert result["build_passed"] is True
    assert calls == [["pnpm", "install", "--frozen-lockfile"], ["pnpm", "run", "build"]]
    with Session(get_engine()) as session:
        gate = session.query(GateResult).filter_by(run_id=run_id, gate_name="build").one()
        assert gate.passed is True
        assert gate.command == "pnpm install --frozen-lockfile && pnpm run build"


def test_test_gate_fails_when_real_typecheck_command_fails(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id = "78787878-7878-7878-7878-787878787878"
    worktree_path = tmp_path / "worktree"
    target_path = worktree_path / "projects" / "tutor-platform"
    _write_package(target_path)
    _create_run(run_id, worktree_path)

    class FakeCommandRunner:
        def run(self, command, cwd, stdout_path, stderr_path, timeout_seconds=900):
            exit_code = 1 if list(command) == ["pnpm", "run", "typecheck"] else 0
            Path(stdout_path).write_text("stdout\n", encoding="utf-8")
            Path(stderr_path).write_text("type error\n" if exit_code else "", encoding="utf-8")
            return CommandResult(
                command=list(command),
                cwd=Path(cwd),
                exit_code=exit_code,
                stdout_path=Path(stdout_path),
                stderr_path=Path(stderr_path),
            )

    monkeypatch.setattr(activities, "CommandRunner", FakeCommandRunner)

    result = run_test_gate(
        {
            "run_id": run_id,
            "worktree_path": str(worktree_path),
            "changed_files": ["projects/tutor-platform/package.json"],
        }
    )

    assert result["test_passed"] is False
    with Session(get_engine()) as session:
        gate = session.query(GateResult).filter_by(run_id=run_id, gate_name="test").one()
        step = session.query(WorkflowStep).filter_by(run_id=run_id, name="test_gate").one()
        assert gate.passed is False
        assert step.status == "failed"


def test_acceptance_gate_fails_tutor_platform_missing_admin_and_api_client(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id = "79797979-7979-7979-7979-797979797979"
    worktree_path = tmp_path / "worktree"
    target_path = worktree_path / "projects" / "tutor-platform"
    _write_package(target_path)
    (target_path / "weapp" / "services").mkdir(parents=True)
    (target_path / "api").mkdir(parents=True)
    (target_path / "api" / "openapi.json").write_text(
        json.dumps({"paths": {"/health": {}, "/auth/login": {}}}),
        encoding="utf-8",
    )
    _create_run(run_id, worktree_path)

    result = run_acceptance_gate(
        {
            "run_id": run_id,
            "requirement": "微信原生小程序 + Vue 3 / Element Plus 管理后台 + NestJS + PostgreSQL + Redis + COS，做成前后端都能运行的完整项目。",
            "worktree_path": str(worktree_path),
            "changed_files": ["projects/tutor-platform/package.json"],
        }
    )

    assert result["acceptance_passed"] is False
    assert "apps/admin/package.json" in result["acceptance_failures"]
    assert "weapp/services/api-client.js" in result["acceptance_failures"]
    with Session(get_engine()) as session:
        gate = session.query(GateResult).filter_by(run_id=run_id, gate_name="acceptance").one()
        assert gate.passed is False


def test_acceptance_gate_accepts_admin_web_package_for_admin_frontend(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    run_id = "80808080-8080-8080-8080-808080808080"
    worktree_path = tmp_path / "worktree"
    _write_package(worktree_path)
    admin_web = worktree_path / "admin-web"
    admin_web.mkdir()
    (admin_web / "package.json").write_text(
        json.dumps(
            {
                "dependencies": {
                    "vue": "^3.5.0",
                    "element-plus": "^2.11.0",
                }
            }
        ),
        encoding="utf-8",
    )
    _create_run(run_id, worktree_path)

    result = run_acceptance_gate(
        {
            "run_id": run_id,
            "requirement": "基于现有 Vue 3 / Element Plus 管理后台完成咖啡门店点餐系统。",
            "worktree_path": str(worktree_path),
            "changed_files": ["admin-web/package.json"],
        }
    )

    assert result["acceptance_passed"] is True
    assert result["acceptance_failures"] == []
