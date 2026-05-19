from __future__ import annotations

import asyncio
import importlib
import inspect
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import reset_settings_cache
from app.db.models import Artifact, Base, CodexCall, CodexWorkerTask, GateResult, WorkflowRun, WorkflowStep
from app.db.session import get_engine, reset_engine_for_tests
from app.workflows.temporal_history import TemporalActivityRef


ROOT = Path(__file__).resolve().parents[1]


def _await(value):
    if inspect.isawaitable(value):
        return asyncio.run(value)
    return value


def _configure_app(monkeypatch, tmp_path, start_temporal_workflows: str = "false"):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("START_TEMPORAL_WORKFLOWS", start_temporal_workflows)
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("CODEX_MODE", "exec")
    monkeypatch.setenv("CODEX_MODEL", "gpt-5.4")
    monkeypatch.setenv("CODEX_DRY_RUN", "true")
    monkeypatch.setenv("CODEX_SESSION_MODE", "fresh")
    monkeypatch.setenv("CODEX_PROVIDER", "")
    monkeypatch.setenv("CODEX_API_BASE_URL", "")
    monkeypatch.setenv("CODEX_SERVICE_TIER", "fast")
    reset_settings_cache()
    reset_engine_for_tests()

    import app.api.approvals as approvals_module
    import app.api.artifacts as artifacts_module
    import app.api.runs as runs_module
    import app.main as main_module

    importlib.reload(runs_module)
    importlib.reload(approvals_module)
    importlib.reload(artifacts_module)
    importlib.reload(main_module)

    Base.metadata.create_all(bind=get_engine())
    return main_module, runs_module, approvals_module, artifacts_module


def _console_html(monkeypatch, tmp_path) -> str:
    main_module, _, _, _ = _configure_app(monkeypatch, tmp_path)
    console_route = next(route for route in main_module.app.routes if getattr(route, "path", None) == "/console")
    response = _await(console_route.endpoint())
    assert response.media_type == "text/html"
    return Path(response.path).read_text(encoding="utf-8")


def test_console_page_is_served(monkeypatch, tmp_path):
    html = _console_html(monkeypatch, tmp_path)

    assert "智能软件开发工作台" in html
    assert "/api/runs" in html
    assert "xterm" in html


def test_console_prioritizes_codex_workers_over_temporal_debug(monkeypatch, tmp_path):
    html = _console_html(monkeypatch, tmp_path)

    worker_index = html.index('id="worker-plan-list"')
    temporal_index = html.index('id="step-track"')
    assert worker_index < temporal_index
    assert 'class="panel flow-panel"' in html
    assert "系统流程 / Temporal 调试" in html


def test_console_exposes_current_run_refresh_action(monkeypatch, tmp_path):
    html = _console_html(monkeypatch, tmp_path)

    assert 'id="refresh-current-run"' in html
    assert "刷新当前任务" in html


def test_console_page_exposes_status_guidance_and_log_navigation(monkeypatch, tmp_path):
    html = _console_html(monkeypatch, tmp_path)

    assert 'id="status-callout"' in html
    assert 'id="next-action-list"' in html
    assert 'id="log-navigation"' in html
    assert "状态导览" in html


def test_console_javascript_refreshes_selected_run_summary():
    script = (ROOT / "app" / "ui" / "app.js").read_text(encoding="utf-8")

    assert "async function refreshCurrentRun()" in script
    assert '$("refresh-current-run").addEventListener("click", refreshCurrentRun);' in script
    assert "await loadSummary(state.selectedRunId);" in script


def test_console_javascript_builds_status_guidance_from_backend_contract():
    script = (ROOT / "app" / "ui" / "app.js").read_text(encoding="utf-8")

    assert "function buildConsoleGuide(data)" in script
    assert "function renderOverview(data)" in script
    assert "run.status_label || run.status" in script
    assert "trace.temporal_workflow_id" in script


def test_console_javascript_allows_resuming_running_workers_with_thread_id():
    script = (ROOT / "app" / "ui" / "app.js").read_text(encoding="utf-8")

    assert "function canContinueWorkerTask(task)" in script
    assert "Boolean(task.thread_id)" in script
    assert 'task.status !== "planned"' in script
    assert "canContinueWorkerTask(task) ? \"\" : \"disabled\"" in script
    assert 'task.status === "running" ? "接管继续" : "继续"' in script


def test_console_javascript_exposes_resume_worker_pipeline_action():
    script = (ROOT / "app" / "ui" / "app.js").read_text(encoding="utf-8")

    assert "function canResumeWorkerPipeline" in script
    assert 'api(`/api/runs/${state.selectedRunId}/resume-workers`' in script
    assert "继续后续 Worker" in script


def test_list_runs_returns_recent_runs(monkeypatch, tmp_path):
    _, runs_module, _, _ = _configure_app(monkeypatch, tmp_path)

    with Session(get_engine()) as db:
        first = _await(runs_module.create_run(runs_module.RunCreateRequest(requirement="Build API"), db)).run_id
        second = _await(runs_module.create_run(runs_module.RunCreateRequest(requirement="Build UI"), db)).run_id
        response = _await(runs_module.list_runs(db=db))

    runs = response["runs"]
    assert [run["id"] for run in runs] == [second, first]
    assert runs[0]["requirement"] == "Build UI"
    assert runs[0]["status_label"] == "已接收"
    assert "steps" not in runs[0]
    assert "worker_tasks" not in runs[0]
    assert "artifacts" not in runs[0]


def test_api_allows_chainlit_history_sidebar_origin(monkeypatch, tmp_path):
    main_module, _, _, _ = _configure_app(monkeypatch, tmp_path)

    cors = next(mw for mw in main_module.app.user_middleware if mw.cls.__name__ == "CORSMiddleware")
    assert "http://127.0.0.1:8501" in cors.kwargs["allow_origins"]


def test_codex_log_endpoint_reads_jsonl_output_and_stderr(monkeypatch, tmp_path):
    _, runs_module, _, _ = _configure_app(monkeypatch, tmp_path)
    artifacts_root = tmp_path / "artifacts"
    run_id = "11111111-1111-1111-1111-111111111111"
    codex_dir = artifacts_root / run_id / "codex"
    codex_dir.mkdir(parents=True)
    (codex_dir / "implementation-output.md").write_text("最终回答\n", encoding="utf-8")
    (codex_dir / "implementation.stderr.log").write_text("warning line\n", encoding="utf-8")
    (codex_dir / "implementation.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"event": "session.started"}, ensure_ascii=False),
                "not-json",
                json.dumps({"event": "task.completed", "message": "done"}, ensure_ascii=False),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="测试日志读取",
                status="completed",
            )
        )
        session.commit()

        data = _await(runs_module.get_codex_log(run_id, session))

    assert data["output"] == "最终回答\n"
    assert data["stderr"] == "warning line\n"
    assert data["jsonl_lines"][1] == "not-json"
    assert data["jsonl_events"][0]["event"] == "session.started"
    assert data["jsonl_events"][1]["raw"] == "not-json"
    assert data["timeline"][-1] == {
        "kind": "final_answer",
        "title": "最终回答",
        "body": "最终回答\n",
        "meta": "",
    }


def test_run_summary_collects_artifacts_gates_codex_and_changed_files(monkeypatch, tmp_path):
    _, runs_module, _, _ = _configure_app(monkeypatch, tmp_path)
    artifacts_root = tmp_path / "artifacts"
    worktree_path = tmp_path / "worktrees" / "run"
    run_id = "22222222-2222-2222-2222-222222222222"
    run_dir = artifacts_root / run_id
    codex_dir = run_dir / "codex"
    logs_dir = run_dir / "logs"
    codex_dir.mkdir(parents=True)
    logs_dir.mkdir(parents=True)

    spec_path = run_dir / "spec.md"
    technical_path = run_dir / "technical-decisions.md"
    plan_path = run_dir / "plan.md"
    report_path = run_dir / "acceptance-report.md"
    output_path = codex_dir / "implementation-output.md"
    spec_path.write_text("# Spec\n需求说明\n", encoding="utf-8")
    technical_path.write_text("# Technical Decisions\n技术方案\n", encoding="utf-8")
    plan_path.write_text("# Plan\n执行计划\n", encoding="utf-8")
    report_path.write_text("# Acceptance Report\nBuild: True\n", encoding="utf-8")
    output_path.write_text("Codex 最终说明\n", encoding="utf-8")
    (codex_dir / "implementation.stderr.log").write_text("", encoding="utf-8")
    (codex_dir / "implementation.jsonl").write_text(
        '{"type":"thread.started","thread_id":"019e1f6c-ecde-7372-8309-70cf02cc8f4a"}\n',
        encoding="utf-8",
    )
    worker_dir = codex_dir / "workers" / "01-backend_worker"
    worker_dir.mkdir(parents=True)
    (worker_dir / "prompt.md").write_text("Backend worker prompt\n", encoding="utf-8")
    (worker_dir / "output.md").write_text("Backend worker finished\n", encoding="utf-8")
    (worker_dir / "events.jsonl").write_text(
        json.dumps(
            {
                "type": "item.completed",
                "item": {
                    "type": "agent_message",
                    "text": "Backend worker finished API implementation.",
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (worker_dir / "stderr.log").write_text("", encoding="utf-8")
    (worker_dir / "session.json").write_text(
        '{"thread_id":"worker-thread-1"}\n',
        encoding="utf-8",
    )
    (logs_dir / "test-gate.log").write_text("tests passed\n", encoding="utf-8")

    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="测试摘要",
                status="completed",
                worktree_path=str(worktree_path),
                branch_name="agentic/test",
            )
        )
        session.add(
            WorkflowStep(
                id="step-1",
                run_id=run_id,
                name="implementation",
                status="succeeded",
                attempt=1,
                summary="Codex step completed",
            )
        )
        session.add(
            GateResult(
                id="gate-1",
                run_id=run_id,
                gate_name="test",
                command="pytest",
                exit_code=0,
                log_path=str(logs_dir / "test-gate.log"),
                passed=True,
            )
        )
        session.add(
            CodexCall(
                id="codex-1",
                run_id=run_id,
                mode="exec",
                cwd=str(worktree_path),
                model="gpt-5.4",
                sandbox="workspace-write",
                exit_code=0,
                thread_id="019e1f6c-ecde-7372-8309-70cf02cc8f4a",
                output_path=str(output_path),
                changed_files_json=["README.md", "app/main.py"],
            )
        )
        session.add(
            CodexWorkerTask(
                id="worker-1",
                run_id=run_id,
                sequence=1,
                role="backend_worker",
                stage="implementation",
                status="planned",
                objective="实现后端 API",
                allowed_paths_json=["app/api/**"],
                depends_on_json=[],
                worktree_path=None,
                thread_id="worker-thread-1",
                last_summary="等待执行",
            )
        )
        for artifact_id, kind, path in [
            ("artifact-technical", "technical_decisions", technical_path),
            ("artifact-spec", "spec", spec_path),
            ("artifact-plan", "plan", plan_path),
            ("artifact-report", "report", report_path),
            ("artifact-log", "log", output_path),
        ]:
            session.add(
                Artifact(
                    id=artifact_id,
                    run_id=run_id,
                    kind=kind,
                    path=str(path),
                    sha256="0" * 64,
                )
            )
        session.commit()

        data = _await(runs_module.get_run_summary(run_id, session))

    assert data["run"]["status"] == "completed"
    assert data["status_label"] == "已完成"
    assert data["run"]["steps"][0]["description"] == "调用 codex exec 在隔离 worktree 中完成代码实现，并记录输出、日志和改动文件。"
    assert data["run"]["steps"][0]["executor"] == "Codex exec"
    assert data["run"]["steps"][0]["is_codex_step"] is True
    assert data["run"]["steps"][0]["temporal_activity_id"] is None
    assert data["run"]["steps"][0]["temporal_activity_type"] is None
    assert data["documents"]["technical_decisions"].startswith("# Technical Decisions")
    assert data["documents"]["spec"].startswith("# Spec")
    assert data["documents"]["plan"].startswith("# Plan")
    assert data["documents"]["acceptance_report"].startswith("# Acceptance Report")
    assert data["codex"]["output"] == "Codex 最终说明\n"
    assert data["codex"]["session"]["thread_id"] == "019e1f6c-ecde-7372-8309-70cf02cc8f4a"
    assert data["codex"]["session"]["mode"] == "exec"
    assert data["codex"]["session"]["cwd"] == str(worktree_path)
    assert data["runtime"] == {
        "codex_provider": "",
        "codex_mode": "exec",
        "codex_model": "gpt-5.4",
        "codex_dry_run": True,
        "codex_session_mode": "fresh",
        "codex_api_base_url": "",
        "codex_service_tier": "fast",
    }
    worker = data["worker_tasks"][0]
    assert worker["codex_label"] == "Codex #1"
    assert worker["id"] == "worker-1"
    assert worker["sequence"] == 1
    assert worker["role"] == "backend_worker"
    assert worker["stage"] == "implementation"
    assert worker["status"] == "planned"
    assert worker["status_label"] == "等待执行"
    assert worker["objective"] == "实现后端 API"
    assert worker["allowed_paths"] == ["app/api/**"]
    assert worker["depends_on"] == []
    assert worker["worktree_path"] is None
    assert worker["thread_id"] == "worker-thread-1"
    assert worker["last_summary"] == "等待执行"
    assert worker["execution_paths"] == {
        "worker_dir": str(worker_dir),
        "prompt": str(worker_dir / "prompt.md"),
        "output": str(worker_dir / "output.md"),
        "events": str(worker_dir / "events.jsonl"),
        "stderr": str(worker_dir / "stderr.log"),
        "session": str(worker_dir / "session.json"),
    }
    assert worker["execution_snapshot"] == {
        "event_count": 1,
        "latest_event": "Backend worker finished API implementation.",
        "output_excerpt": "Backend worker finished\n",
        "stderr_excerpt": "",
    }
    assert worker["changed_files"] == []
    assert worker["trace"]["thread_id"] == "worker-thread-1"
    assert data["run"]["worker_tasks"][0]["role"] == "backend_worker"
    assert data["changed_files"] == ["README.md", "app/main.py"]
    assert data["gate_summary"] == {"passed": 1, "failed": 0, "total": 1}
    assert data["ai_summary"]["merge_recommendation"] == "建议合并"
    assert "README.md" in data["ai_summary"]["summary_markdown"]
    assert "app/main.py" in data["ai_summary"]["summary_markdown"]


def test_run_summary_recovers_worker_thread_id_from_worker_artifacts(monkeypatch, tmp_path):
    _, runs_module, _, _ = _configure_app(monkeypatch, tmp_path)
    artifacts_root = tmp_path / "artifacts"
    run_id = "23232323-2323-2323-2323-232323232323"
    worker_dir = artifacts_root / run_id / "codex" / "workers" / "03-frontend_worker"
    worker_dir.mkdir(parents=True)
    (worker_dir / "events.jsonl").write_text(
        '{"type":"thread.started","thread_id":"worker-thread-from-jsonl"}\n',
        encoding="utf-8",
    )
    (worker_dir / "output.md").write_text("", encoding="utf-8")
    (worker_dir / "stderr.log").write_text("", encoding="utf-8")

    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="测试 worker thread 回填",
                status="worker_executing",
                worktree_path=str(tmp_path / "worktree"),
            )
        )
        session.add(
            CodexWorkerTask(
                id="worker-frontend-1",
                run_id=run_id,
                sequence=3,
                role="frontend_worker",
                stage="implementation",
                status="running",
                objective="实现控制台",
                allowed_paths_json=["app/ui/**"],
                depends_on_json=[],
                worktree_path=str(tmp_path / "worktree"),
                thread_id=None,
                last_summary="正在执行",
            )
        )
        session.commit()

        worker = _await(runs_module.get_run_summary(run_id, session))["worker_tasks"][0]

    assert worker["thread_id"] == "worker-thread-from-jsonl"
    assert worker["trace"]["thread_id"] == "worker-thread-from-jsonl"


def test_run_summary_binds_temporal_generated_activity_ids(monkeypatch, tmp_path):
    async def fake_safe_temporal_activity_refs(run):
        return [
            TemporalActivityRef(
                scheduled_event_id=87,
                activity_id="14",
                activity_type="archive_run",
            )
        ]

    _, runs_module, _, _ = _configure_app(monkeypatch, tmp_path, start_temporal_workflows="true")
    monkeypatch.setattr(
        runs_module,
        "safe_temporal_activity_refs",
        fake_safe_temporal_activity_refs,
    )
    run_id = "33333333-3333-3333-3333-333333333333"

    with Session(get_engine()) as session:
        session.add(
            WorkflowRun(
                id=run_id,
                temporal_workflow_id=f"sdlc-{run_id}",
                requirement="测试 Temporal 活动绑定",
                status="completed",
            )
        )
        session.add(
            WorkflowStep(
                id="step-archive",
                run_id=run_id,
                name="archive",
                status="succeeded",
                attempt=1,
                summary="Run archived",
            )
        )
        session.commit()

        step = _await(runs_module.get_run_summary(run_id, session))["run"]["steps"][0]

    assert step["name"] == "archive"
    assert step["temporal_activity_id"] == "14"
    assert step["temporal_activity_type"] == "archive_run"
    assert step["temporal_scheduled_event_id"] == 87
