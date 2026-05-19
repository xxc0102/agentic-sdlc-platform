from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.db.models import CodexCall, WorkflowRun
from app.runners.codex_log_parser import build_codex_timeline, extract_thread_id
from app.workflows.run_state import (
    TERMINAL_RUN_STATUSES,
    run_status_label,
    worker_status_label,
)
from app.workflows.step_catalog import describe_workflow_step
from app.workflows.temporal_history import (
    TemporalActivityRef,
    bind_temporal_activity_refs,
)
from app.workflows.tracing import build_trace_context
from app.workflows.worker_paths import worker_artifact_dir


def ordered_steps(run: WorkflowRun) -> list[Any]:
    return sorted(
        run.steps,
        key=lambda step: (
            step.started_at is None,
            str(step.started_at or ""),
            step.name,
        ),
    )


def ordered_worker_tasks(run: WorkflowRun) -> list[Any]:
    return sorted(run.worker_tasks, key=lambda task: (task.sequence, task.role))


def worker_execution_paths(task: Any) -> dict[str, str]:
    worker_dir = worker_artifact_dir(
        get_settings().artifacts_root,
        str(task.run_id),
        int(task.sequence),
        str(task.role),
    )
    return {
        "worker_dir": str(worker_dir),
        "prompt": str(worker_dir / "prompt.md"),
        "output": str(worker_dir / "output.md"),
        "events": str(worker_dir / "events.jsonl"),
        "stderr": str(worker_dir / "stderr.log"),
        "session": str(worker_dir / "session.json"),
    }


def read_text(path: Path | None, max_chars: int = 120_000) -> str:
    if path is None or not path.exists() or not path.is_file():
        return ""
    content = path.read_text(encoding="utf-8", errors="replace")
    if len(content) <= max_chars:
        return content
    return content[-max_chars:]


def jsonl_events(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for line in read_text(path).splitlines():
        if not line.strip():
            continue
        try:
            loaded = json.loads(line)
            events.append(loaded if isinstance(loaded, dict) else {"value": loaded})
        except json.JSONDecodeError:
            events.append({"raw": line})
    return events


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists() or not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return {}
    return loaded if isinstance(loaded, dict) else {}


def worker_artifact_thread_id(paths: dict[str, str]) -> str | None:
    session_data = read_json(Path(paths["session"]))
    session_thread_id = session_data.get("thread_id") or session_data.get("resumed_from_thread_id")
    if session_thread_id:
        return str(session_thread_id)
    return extract_thread_id(jsonl_events(Path(paths["events"])))


def event_summary(event: dict[str, Any]) -> str:
    if "raw" in event:
        return str(event["raw"])
    item = event.get("item")
    if isinstance(item, dict):
        for key in ("text", "command", "aggregated_output"):
            value = item.get(key)
            if value:
                return str(value)
    for key in ("message", "error", "type", "event"):
        if event.get(key):
            return str(event[key])
    return json.dumps(event, ensure_ascii=False)


def worker_execution_snapshot(paths: dict[str, str]) -> dict[str, Any]:
    events = jsonl_events(Path(paths["events"]))
    latest_event = ""
    for event in reversed(events):
        latest_event = event_summary(event)
        if latest_event:
            break
    return {
        "event_count": len(events),
        "latest_event": latest_event[:2000],
        "output_excerpt": read_text(Path(paths["output"]), max_chars=2000),
        "stderr_excerpt": read_text(Path(paths["stderr"]), max_chars=2000),
    }


def worker_changed_files(task: Any, paths: dict[str, str]) -> list[str]:
    calls = list(task.run.codex_calls) if task.run is not None else []
    matching_calls = [
        call
        for call in calls
        if (
            call.output_path == paths["output"]
            or (task.thread_id and call.thread_id == task.thread_id)
        )
        and str(call.mode).startswith("worker")
        and isinstance(call.changed_files_json, list)
    ]
    if not matching_calls:
        return []
    latest_call = sorted(matching_calls, key=lambda call: str(call.created_at), reverse=True)[0]
    return [str(file) for file in latest_call.changed_files_json or []]


def worker_task_to_dict(task: Any) -> dict[str, Any]:
    allowed_paths = task.allowed_paths_json if isinstance(task.allowed_paths_json, list) else []
    depends_on = task.depends_on_json if isinstance(task.depends_on_json, list) else []
    execution_paths = worker_execution_paths(task)
    thread_id = task.thread_id or worker_artifact_thread_id(execution_paths)
    return {
        "codex_label": f"Codex #{task.sequence}",
        "id": task.id,
        "sequence": task.sequence,
        "role": task.role,
        "stage": task.stage,
        "status": task.status,
        "status_label": worker_status_label(task.status),
        "objective": task.objective,
        "allowed_paths": [str(path) for path in allowed_paths],
        "depends_on": [str(role) for role in depends_on],
        "worktree_path": task.worktree_path,
        "thread_id": thread_id,
        "last_summary": task.last_summary,
        "execution_paths": execution_paths,
        "execution_snapshot": worker_execution_snapshot(execution_paths),
        "changed_files": worker_changed_files(task, execution_paths),
        "trace": build_trace_context(
            run_id=str(task.run_id),
            temporal_workflow_id=task.run.temporal_workflow_id if task.run is not None else None,
            task_id=str(task.id),
            worker_role=str(task.role),
            status=str(task.status),
            thread_id=str(thread_id) if thread_id else None,
            step="worker_task",
        ),
    }


def step_to_dict(
    step: Any,
    temporal_activity_ref: TemporalActivityRef | None = None,
) -> dict[str, Any]:
    step_description = describe_workflow_step(step.name)
    return {
        "id": step.id,
        "name": step.name,
        "status": step.status,
        "attempt": step.attempt,
        "summary": step.summary,
        "description": step_description.description,
        "executor": step_description.executor,
        "is_codex_step": step_description.is_codex_step,
        "temporal_activity_id": temporal_activity_ref.activity_id if temporal_activity_ref else None,
        "temporal_activity_type": temporal_activity_ref.activity_type if temporal_activity_ref else None,
        "temporal_scheduled_event_id": temporal_activity_ref.scheduled_event_id
        if temporal_activity_ref
        else None,
    }


def run_to_dict(
    run: WorkflowRun,
    temporal_activity_refs: list[TemporalActivityRef] | None = None,
) -> dict[str, Any]:
    steps = ordered_steps(run)
    bindings = bind_temporal_activity_refs(
        [step.name for step in steps],
        temporal_activity_refs or [],
    )
    return {
        "id": run.id,
        "temporal_workflow_id": run.temporal_workflow_id,
        "requirement": run.requirement,
        "status": run.status,
        "status_label": run_status_label(run.status),
        "repo_url": run.repo_url,
        "project_path": run.project_path,
        "worktree_path": run.worktree_path,
        "branch_name": run.branch_name,
        "worker_tasks": [worker_task_to_dict(task) for task in ordered_worker_tasks(run)],
        "steps": [
            step_to_dict(step, temporal_activity_ref)
            for step, temporal_activity_ref in zip(steps, bindings, strict=True)
        ],
        "gate_results": [
            {
                "id": gate.id,
                "gate_name": gate.gate_name,
                "command": gate.command,
                "exit_code": gate.exit_code,
                "log_path": gate.log_path,
                "passed": gate.passed,
            }
            for gate in run.gate_results
        ],
        "artifacts": [
            {
                "id": artifact.id,
                "kind": artifact.kind,
                "path": artifact.path,
                "sha256": artifact.sha256,
            }
            for artifact in run.artifacts
        ],
    }


def run_list_item(run: WorkflowRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "temporal_workflow_id": run.temporal_workflow_id,
        "requirement": run.requirement,
        "status": run.status,
        "status_label": run_status_label(run.status),
        "repo_url": run.repo_url,
        "project_path": run.project_path,
        "worktree_path": run.worktree_path,
        "branch_name": run.branch_name,
        "created_at": str(run.created_at),
        "updated_at": str(run.updated_at),
    }


def latest_codex_call(run: WorkflowRun) -> CodexCall | None:
    if not run.codex_calls:
        return None
    return sorted(run.codex_calls, key=lambda call: str(call.created_at), reverse=True)[0]


def known_codex_paths(run_id: str, latest_call: CodexCall | None) -> dict[str, Path]:
    settings = get_settings()
    codex_dir = settings.artifacts_root / run_id / "codex"
    output_path = Path(latest_call.output_path) if latest_call and latest_call.output_path else None
    return {
        "output": output_path or codex_dir / "implementation-output.md",
        "jsonl": codex_dir / "implementation.jsonl",
        "stderr": codex_dir / "implementation.stderr.log",
        "session": codex_dir / "session.json",
    }


def run_trace(run: WorkflowRun, latest_call: CodexCall | None = None) -> dict[str, Any]:
    active_call = latest_call or latest_codex_call(run)
    worker_threads = {
        str(task.id): str(task.thread_id)
        for task in ordered_worker_tasks(run)
        if getattr(task, "thread_id", None)
    }
    trace = build_trace_context(
        run_id=str(run.id),
        temporal_workflow_id=str(run.temporal_workflow_id),
        status=str(run.status),
        thread_id=str(active_call.thread_id) if active_call and active_call.thread_id else None,
        step="run",
    )
    trace.update(
        {
            "project_path": run.project_path,
            "worktree_path": run.worktree_path,
            "worker_thread_ids": worker_threads,
        }
    )
    return trace


def codex_log_payload(run: WorkflowRun) -> dict[str, Any]:
    latest_call = latest_codex_call(run)
    paths = known_codex_paths(run.id, latest_call)
    output = read_text(paths["output"])
    stderr = read_text(paths["stderr"])
    jsonl_text = read_text(paths["jsonl"])
    jsonl_lines = [line for line in jsonl_text.splitlines() if line.strip()]
    jsonl_payload: list[dict[str, Any]] = []
    for line in jsonl_lines:
        try:
            event = json.loads(line)
            jsonl_payload.append(event if isinstance(event, dict) else {"value": event})
        except json.JSONDecodeError:
            jsonl_payload.append({"raw": line})
    session_data: dict[str, Any] = {}
    session_text = read_text(paths["session"], max_chars=20_000)
    if session_text:
        try:
            loaded_session = json.loads(session_text)
            if isinstance(loaded_session, dict):
                session_data = loaded_session
        except json.JSONDecodeError:
            session_data = {}
    parsed_thread_id = extract_thread_id(jsonl_payload)
    session_payload = {
        "mode": latest_call.mode if latest_call else session_data.get("mode"),
        "thread_id": (latest_call.thread_id if latest_call else None)
        or session_data.get("thread_id")
        or parsed_thread_id,
        "resumed_from_thread_id": session_data.get("resumed_from_thread_id"),
        "resumed_from_run_id": session_data.get("resumed_from_run_id"),
        "cwd": (latest_call.cwd if latest_call else None) or session_data.get("cwd"),
        "model": (latest_call.model if latest_call else None) or session_data.get("model"),
        "sandbox": (latest_call.sandbox if latest_call else None) or session_data.get("sandbox"),
        "trace": session_data.get("trace")
        or build_trace_context(
            run_id=run.id,
            temporal_workflow_id=run.temporal_workflow_id,
            status=run.status,
            thread_id=(latest_call.thread_id if latest_call else None) or parsed_thread_id,
            step="codex_session",
        ),
    }
    return {
        "run_id": run.id,
        "trace": run_trace(run, latest_call),
        "paths": {name: str(path) for name, path in paths.items()},
        "session": session_payload,
        "output": output,
        "stderr": stderr,
        "jsonl_lines": jsonl_lines,
        "jsonl_events": jsonl_payload,
        "timeline": build_codex_timeline(jsonl_payload, output=output, stderr=stderr),
    }


def document_payload(run: WorkflowRun) -> dict[str, str]:
    documents = {
        "technical_decisions": "",
        "spec": "",
        "plan": "",
        "worker_plan": "",
        "review": "",
        "deployment_plan": "",
        "acceptance_report": "",
    }
    for artifact in run.artifacts:
        path = Path(artifact.path)
        if artifact.kind == "technical_decisions":
            documents["technical_decisions"] = read_text(path)
        elif artifact.kind == "spec":
            documents["spec"] = read_text(path)
        elif artifact.kind == "plan":
            documents["plan"] = read_text(path)
        elif artifact.kind == "worker_plan_markdown":
            documents["worker_plan"] = read_text(path)
        elif path.name == "review.md":
            documents["review"] = read_text(path)
        elif artifact.kind == "deployment_plan":
            documents["deployment_plan"] = read_text(path)
        elif path.name == "acceptance-report.md":
            documents["acceptance_report"] = read_text(path)
    return documents


def changed_files(run: WorkflowRun) -> list[str]:
    latest_call = latest_codex_call(run)
    if latest_call is None or not isinstance(latest_call.changed_files_json, list):
        return []
    return [str(item) for item in latest_call.changed_files_json]


def gate_summary(run: WorkflowRun) -> dict[str, int]:
    total = len(run.gate_results)
    passed = sum(1 for gate in run.gate_results if gate.passed)
    return {"passed": passed, "failed": total - passed, "total": total}


def ai_summary(run: WorkflowRun, changed_file_list: list[str], gate_totals: dict[str, int]) -> dict[str, Any]:
    terminal = run.status in TERMINAL_RUN_STATUSES
    all_gates_passed = gate_totals["total"] > 0 and gate_totals["failed"] == 0
    if run.status == "completed" and all_gates_passed:
        recommendation = "建议合并"
        next_steps = [
            "查看 worktree diff，确认改动符合需求。",
            "把隔离分支推送到 Gitea，并创建 Pull Request。",
            "运行 PR-Agent 审查，处理 review 建议后再合并。",
        ]
    elif terminal:
        recommendation = "暂不建议合并"
        next_steps = [
            "先查看失败步骤、gate 日志和 Codex stderr。",
            "修复问题后重新运行工作流或发起返工。",
        ]
    else:
        recommendation = "等待任务完成"
        next_steps = [
            "继续观察 Codex 执行日志和 workflow 步骤。",
            "任务完成后再判断是否创建 PR。",
        ]

    changed_text = "\n".join(f"- {file}" for file in changed_file_list) if changed_file_list else "- 暂无"
    summary_markdown = "\n".join(
        [
            "## AI 结果总结",
            "",
            f"- 当前状态：{run_status_label(run.status)}",
            f"- 合并建议：{recommendation}",
            f"- Gate：通过 {gate_totals['passed']}，失败 {gate_totals['failed']}，总数 {gate_totals['total']}",
            "",
            "### 改动文件",
            "",
            changed_text,
            "",
            "### 下一步",
            "",
            *[f"- {step}" for step in next_steps],
        ]
    )
    return {
        "merge_recommendation": recommendation,
        "changed_files": changed_file_list,
        "next_steps": next_steps,
        "summary_markdown": summary_markdown,
    }


def run_summary(
    run: WorkflowRun,
    temporal_activity_refs: list[TemporalActivityRef] | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    run_dict = run_to_dict(run, temporal_activity_refs)
    codex_log = codex_log_payload(run)
    changed_file_list = changed_files(run)
    gate_totals = gate_summary(run)
    summary = ai_summary(run, changed_file_list, gate_totals)
    trace = run_trace(run, latest_codex_call(run))
    return {
        "run": run_dict,
        "trace": trace,
        "status_label": run_status_label(run.status),
        "is_terminal": run.status in TERMINAL_RUN_STATUSES,
        "changed_files": changed_file_list,
        "worker_tasks": run_dict["worker_tasks"],
        "runtime": {
            "codex_provider": settings.codex_provider,
            "codex_mode": settings.codex_mode,
            "codex_model": settings.codex_model,
            "codex_dry_run": settings.codex_dry_run,
            "codex_session_mode": settings.codex_session_mode,
            "codex_api_base_url": settings.codex_api_base_url,
            "codex_service_tier": settings.codex_service_tier,
        },
        "gate_summary": gate_totals,
        "ai_summary": summary,
        "documents": document_payload(run),
        "codex": codex_log,
        "paths": {
            "project_path": run.project_path,
            "worktree_path": run.worktree_path,
            "artifacts_dir": str(settings.artifacts_root / run.id),
        },
        "result_summary": {
            "title": f"{run_status_label(run.status)}：{run.requirement}",
            "changed_file_count": len(changed_file_list),
            "gate_passed_count": gate_totals["passed"],
            "gate_failed_count": gate_totals["failed"],
            "codex_output_excerpt": codex_log["output"][:2000],
        },
    }
