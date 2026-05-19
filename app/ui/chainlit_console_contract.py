from __future__ import annotations

import re
from typing import Any


_CAMEL_BOUNDARY_PATTERN = re.compile(r"(?<!^)(?=[A-Z])")


def _pick(mapping: dict[str, Any] | None, *keys: str, default: Any = None) -> Any:
    if not isinstance(mapping, dict):
        return default
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return default


def _normalize_key(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    normalized = _CAMEL_BOUNDARY_PATTERN.sub("_", text)
    normalized = re.sub(r"[\s\-]+", "_", normalized).strip("_").lower()
    return re.sub(r"_+", "_", normalized)


def normalize_run_status(value: Any) -> str:
    status = _normalize_key(value)
    if not status:
        return ""
    if status == "temporal_start_failed":
        return status
    if status.startswith("technical_review") or (
        "technical" in status and "review" in status
    ):
        return "technical_review"
    if status.startswith("spec_review") or status.startswith("spec_wait") or status in {
        "spec_pending",
        "spec",
    }:
        return "spec_waiting"
    if status.startswith("worker_execut") or status in {
        "implementation_running",
        "execution_running",
        "running",
        "in_progress",
        "executing",
    }:
        return "worker_executing"
    if "cancel" in status:
        return "cancelled"
    if "fail" in status or status in {"error", "errored"}:
        return "failed"
    if status in {"completed", "complete", "done", "succeeded", "success"}:
        return "completed"
    return status


def normalize_worker_status(value: Any) -> str:
    status = _normalize_key(value)
    if not status:
        return ""
    if "cancel" in status:
        return "cancelled"
    if "fail" in status or status in {"error", "errored"}:
        return "failed"
    if status in {"running", "in_progress", "executing"}:
        return "running"
    if status in {"planned", "pending"}:
        return "planned"
    if status in {"completed", "complete", "done"}:
        return "completed"
    if status in {"succeeded", "success"}:
        return "succeeded"
    return status


def _normalize_execution_snapshot(snapshot: Any) -> dict[str, Any]:
    if not isinstance(snapshot, dict):
        return {}
    return {
        "latest_event": _pick(snapshot, "latest_event", "latestEvent", default="") or "",
        "output_excerpt": _pick(snapshot, "output_excerpt", "outputExcerpt", default="") or "",
        "event_count": _pick(snapshot, "event_count", "eventCount", default=0) or 0,
    }


def _normalize_execution_paths(paths: Any) -> dict[str, Any]:
    if not isinstance(paths, dict):
        return {}
    return {
        "worker_dir": _pick(paths, "worker_dir", "workerDir", default="") or "",
        "prompt": _pick(paths, "prompt", default="") or "",
        "events": _pick(paths, "events", default="") or "",
        "output": _pick(paths, "output", default="") or "",
        "stderr": _pick(paths, "stderr", default="") or "",
        "session": _pick(paths, "session", default="") or "",
    }


def normalize_worker_task(task: Any) -> dict[str, Any]:
    if not isinstance(task, dict):
        return {}
    return {
        **task,
        "id": _pick(task, "id", default="") or "",
        "sequence": _pick(task, "sequence", default=None),
        "role": _pick(task, "role", default="") or "",
        "objective": _pick(task, "objective", default="") or "",
        "stage": _pick(task, "stage", default="") or "",
        "status": normalize_worker_status(_pick(task, "status", default="")),
        "status_label": _pick(task, "status_label", "statusLabel", default="") or "",
        "thread_id": _pick(task, "thread_id", "threadId", default="") or "",
        "codex_label": _pick(task, "codex_label", "codexLabel", default="") or "",
        "last_summary": _pick(task, "last_summary", "lastSummary", default="") or "",
        "depends_on": list(_pick(task, "depends_on", "dependsOn", default=[]) or []),
        "allowed_paths": list(_pick(task, "allowed_paths", "allowedPaths", default=[]) or []),
        "changed_files": list(_pick(task, "changed_files", "changedFiles", default=[]) or []),
        "execution_snapshot": _normalize_execution_snapshot(
            _pick(task, "execution_snapshot", "executionSnapshot", default={})
        ),
        "execution_paths": _normalize_execution_paths(
            _pick(task, "execution_paths", "executionPaths", default={})
        ),
    }


def normalize_run(run: Any) -> dict[str, Any]:
    if not isinstance(run, dict):
        return {"id": "", "status": "", "requirement": ""}
    worker_tasks = _pick(run, "worker_tasks", "workerTasks", default=[]) or []
    return {
        **run,
        "id": _pick(run, "id", "run_id", "runId", default="") or "",
        "status": normalize_run_status(_pick(run, "status", "phase", "state", default="")),
        "status_label": _pick(run, "status_label", "statusLabel", default="") or "",
        "requirement": _pick(run, "requirement", "title", "name", default="") or "",
        "temporal_workflow_id": _pick(
            run,
            "temporal_workflow_id",
            "temporalWorkflowId",
            "workflow_id",
            "workflowId",
            default="",
        )
        or "",
        "worker_tasks": [normalize_worker_task(task) for task in worker_tasks if isinstance(task, dict)],
        "steps": list(_pick(run, "steps", default=[]) or []),
        "gate_results": list(_pick(run, "gate_results", "gateResults", default=[]) or []),
    }


def normalize_documents(documents: Any) -> dict[str, Any]:
    if not isinstance(documents, dict):
        return {}
    return {
        "technical_decisions": _pick(
            documents,
            "technical_decisions",
            "technicalDecisions",
            "technical_decision",
            "technicalDecision",
            default="",
        )
        or "",
        "spec": _pick(documents, "spec", "spec_markdown", "specMarkdown", default="") or "",
        "acceptance_report": _pick(
            documents,
            "acceptance_report",
            "acceptanceReport",
            default="",
        )
        or "",
        "worker_plan": _pick(documents, "worker_plan", "workerPlan", default="") or "",
        "plan": _pick(documents, "plan", default="") or "",
        "review": _pick(documents, "review", default="") or "",
    }


def normalize_trace(trace: Any) -> dict[str, Any]:
    if not isinstance(trace, dict):
        return {}
    return {
        "run_id": _pick(trace, "run_id", "runId", default="") or "",
        "temporal_workflow_id": _pick(
            trace,
            "temporal_workflow_id",
            "temporalWorkflowId",
            "workflow_id",
            "workflowId",
            default="",
        )
        or "",
        "thread_id": _pick(trace, "thread_id", "threadId", default="") or "",
    }


def normalize_paths(paths: Any) -> dict[str, Any]:
    if not isinstance(paths, dict):
        return {}
    return {
        "project_path": _pick(paths, "project_path", "projectPath", default="") or "",
        "worktree_path": _pick(paths, "worktree_path", "worktreePath", default="") or "",
        "artifacts_dir": _pick(paths, "artifacts_dir", "artifactsDir", default="") or "",
    }


def normalize_gate_summary(summary: Any) -> dict[str, int]:
    if not isinstance(summary, dict):
        return {"passed": 0, "failed": 0, "total": 0}
    return {
        "passed": int(_pick(summary, "passed", default=0) or 0),
        "failed": int(_pick(summary, "failed", default=0) or 0),
        "total": int(_pick(summary, "total", default=0) or 0),
    }


def normalize_runtime(runtime: Any) -> dict[str, Any]:
    if not isinstance(runtime, dict):
        return {}
    return {
        "codex_dry_run": bool(_pick(runtime, "codex_dry_run", "codexDryRun", default=False)),
        "codex_provider": _pick(runtime, "codex_provider", "codexProvider", default="") or "",
        "codex_mode": _pick(runtime, "codex_mode", "codexMode", default="") or "",
        "codex_model": _pick(runtime, "codex_model", "codexModel", default="") or "",
        "codex_session_mode": _pick(
            runtime,
            "codex_session_mode",
            "codexSessionMode",
            default="",
        )
        or "",
        "codex_api_base_url": _pick(runtime, "codex_api_base_url", "codexApiBaseUrl", default="")
        or "",
        "codex_service_tier": _pick(runtime, "codex_service_tier", "codexServiceTier", default="")
        or "",
    }


def normalize_ai_summary(summary: Any) -> dict[str, Any]:
    if not isinstance(summary, dict):
        return {}
    return {
        "merge_recommendation": _pick(
            summary,
            "merge_recommendation",
            "mergeRecommendation",
            default="",
        )
        or "",
        "summary_markdown": _pick(summary, "summary_markdown", "summaryMarkdown", default="") or "",
    }


def normalize_result_summary(summary: Any) -> dict[str, Any]:
    if not isinstance(summary, dict):
        return {}
    return {
        "title": _pick(summary, "title", default="") or "",
    }


def normalize_codex_payload(codex: Any) -> dict[str, Any]:
    if not isinstance(codex, dict):
        return {}
    session = _pick(codex, "session", default={})
    normalized_session = {
        "mode": _pick(session, "mode", default="") or "",
        "thread_id": _pick(session, "thread_id", "threadId", default="") or "",
        "resumed_from_thread_id": _pick(
            session,
            "resumed_from_thread_id",
            "resumedFromThreadId",
            default="",
        )
        or "",
        "cwd": _pick(session, "cwd", default="") or "",
    }
    return {
        **codex,
        "session": normalized_session,
        "timeline": list(_pick(codex, "timeline", default=[]) or []),
        "jsonl_lines": list(_pick(codex, "jsonl_lines", "jsonlLines", default=[]) or []),
        "stderr": _pick(codex, "stderr", default="") or "",
        "output": _pick(codex, "output", default="") or "",
    }


def normalize_run_summary(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {
            "run": normalize_run({}),
            "status_label": "",
            "changed_files": [],
            "gate_summary": {"passed": 0, "failed": 0, "total": 0},
            "worker_tasks": [],
            "documents": {},
            "trace": {},
            "paths": {},
            "runtime": {},
            "codex": {},
            "ai_summary": {},
            "result_summary": {},
            "is_terminal": False,
        }
    run = normalize_run(_pick(payload, "run", default={}) or {})
    worker_tasks = _pick(payload, "worker_tasks", "workerTasks", default=run.get("worker_tasks") or []) or []
    return {
        **payload,
        "run": run,
        "status_label": _pick(payload, "status_label", "statusLabel", default="") or run.get("status_label") or "",
        "changed_files": list(_pick(payload, "changed_files", "changedFiles", default=[]) or []),
        "gate_summary": normalize_gate_summary(
            _pick(payload, "gate_summary", "gateSummary", default={}) or {}
        ),
        "worker_tasks": [normalize_worker_task(task) for task in worker_tasks if isinstance(task, dict)],
        "documents": normalize_documents(_pick(payload, "documents", default={}) or {}),
        "trace": normalize_trace(_pick(payload, "trace", default={}) or {}),
        "paths": normalize_paths(_pick(payload, "paths", default={}) or {}),
        "runtime": normalize_runtime(_pick(payload, "runtime", default={}) or {}),
        "codex": normalize_codex_payload(_pick(payload, "codex", default={}) or {}),
        "ai_summary": normalize_ai_summary(_pick(payload, "ai_summary", "aiSummary", default={}) or {}),
        "result_summary": normalize_result_summary(
            _pick(payload, "result_summary", "resultSummary", default={}) or {}
        ),
        "is_terminal": bool(_pick(payload, "is_terminal", "isTerminal", default=False)),
    }


def normalize_runs_payload(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {"runs": []}
    runs = _pick(payload, "runs", "items", default=[]) or []
    return {
        **payload,
        "runs": [normalize_run(run) for run in runs if isinstance(run, dict)],
    }


def resolve_created_run_id(payload: Any) -> str:
    if not isinstance(payload, dict):
        return ""
    return str(
        _pick(
            payload,
            "run_id",
            "runId",
            default=_pick(_pick(payload, "run", default={}) or {}, "id", "run_id", "runId", default=""),
        )
        or ""
    ).strip()
