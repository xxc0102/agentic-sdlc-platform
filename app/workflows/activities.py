from __future__ import annotations

import hashlib
import json
import subprocess
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session
from temporalio import activity

from app.core.config import PROJECT_ROOT, get_settings
from app.core.project_paths import ensure_project_path_allowed
from app.db.models import Artifact, CodexCall, CodexWorkerTask, GateResult, WorkflowRun, WorkflowStep
from app.db.session import get_engine, init_db
from app.gates.review_gate import write_review_stub
from app.integrations.pr_review import PullRequestDraft, build_pr_review_markdown
from app.runners.codex_exec import CodexExecRequest, CodexExecRunner
from app.runners.codex_log_parser import extract_changed_files, extract_thread_id
from app.runners.command_runner import CommandRunner
from app.runners.git_worktree import GitWorktreeManager, slugify
from app.workflows.deployment import (
    build_deployment_plan_markdown,
    deployment_target_from_settings,
    remote_deploy_commands,
)
from app.workflows.technical_decisions import (
    build_technical_advisor_prompt,
    build_technical_decisions_markdown,
)
from app.workflows.tracing import build_trace_context
from app.workflows.worker_plan import (
    build_fallback_worker_plan,
    build_worker_execution_layers,
    build_worker_plan_prompt,
    parse_worker_plan_response,
    worker_plan_to_markdown,
)


@dataclass(frozen=True)
class CodexResumeSource:
    run_id: str
    thread_id: str
    cwd: Path
    branch_name: str | None


@dataclass(frozen=True)
class WorkerExecutionResult:
    task_id: str
    sequence: int
    role: str
    status: str
    exit_code: int
    thread_id: str | None
    output_path: Path
    json_log_path: Path
    stderr_path: Path
    prompt_path: Path | None
    session_path: Path
    cwd: Path
    changed_files: list[str]
    summary: str
    mode: str


def _now() -> datetime:
    return datetime.now(UTC)


def _session() -> Session:
    init_db()
    return Session(get_engine(), expire_on_commit=False)


def _run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)


def _artifact_dir(run_id: str) -> Path:
    path = get_settings().artifacts_root / run_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def _temporal_workflow_id(run_id: str) -> str | None:
    with _session() as session:
        run = session.get(WorkflowRun, run_id)
        return run.temporal_workflow_id if run is not None else None


def _trace_payload(
    run_id: str,
    *,
    task_id: str | None = None,
    worker_role: str | None = None,
    status: str | None = None,
    step: str | None = None,
    thread_id: str | None = None,
    resumed_from_thread_id: str | None = None,
    resumed_from_run_id: str | None = None,
) -> dict[str, Any]:
    return build_trace_context(
        run_id=run_id,
        temporal_workflow_id=_temporal_workflow_id(run_id),
        task_id=task_id,
        worker_role=worker_role,
        status=status,
        step=step,
        thread_id=thread_id,
        resumed_from_thread_id=resumed_from_thread_id,
        resumed_from_run_id=resumed_from_run_id,
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _record_artifact(session: Session, run_id: str, kind: str, path: Path) -> None:
    session.add(
        Artifact(
            id=str(uuid.uuid4()),
            run_id=run_id,
            kind=kind,
            path=str(path),
            sha256=_sha256(path),
        )
    )


def _record_step(session: Session, run_id: str, name: str, status: str, summary: str) -> None:
    session.add(
        WorkflowStep(
            id=str(uuid.uuid4()),
            run_id=run_id,
            name=name,
            status=status,
            attempt=1,
            started_at=_now(),
            finished_at=_now(),
            summary=summary,
        )
    )


def _set_status(session: Session, run_id: str, status: str) -> None:
    run = session.get(WorkflowRun, run_id)
    if run is not None:
        run.status = status


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _write_json(path: Path, content: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _read_jsonl_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def _read_json_file(path: Path) -> dict[str, Any]:
    if not path.exists() or not path.is_file():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _thread_id_from_codex_artifact(run_id: str) -> str | None:
    jsonl_path = get_settings().artifacts_root / run_id / "codex" / "implementation.jsonl"
    return extract_thread_id(_read_jsonl_events(jsonl_path))


def _thread_id_for_call(call: CodexCall) -> str | None:
    return call.thread_id or _thread_id_from_codex_artifact(call.run_id)


def _effective_codex_session_mode(payload: dict[str, Any]) -> str:
    mode = str(payload.get("codex_session_mode") or get_settings().codex_session_mode).strip().lower()
    return mode if mode in {"fresh", "resume"} else "fresh"


def _find_codex_resume_source(
    session: Session,
    current_run_id: str,
    project_path: Path,
) -> CodexResumeSource | None:
    calls = (
        session.query(CodexCall)
        .join(WorkflowRun)
        .filter(WorkflowRun.project_path == str(project_path))
        .filter(WorkflowRun.id != current_run_id)
        .filter(CodexCall.exit_code == 0)
        .order_by(CodexCall.created_at.desc())
        .all()
    )
    for call in calls:
        thread_id = _thread_id_for_call(call)
        cwd = Path(call.cwd)
        if thread_id and cwd.exists():
            return CodexResumeSource(
                run_id=call.run_id,
                thread_id=thread_id,
                cwd=cwd,
                branch_name=call.run.branch_name if call.run else None,
            )
    return None


def _ensure_seed_repo(project_path: Path, requirement: str) -> None:
    project_path.mkdir(parents=True, exist_ok=True)
    if not (project_path / ".git").exists():
        _run(["git", "init"], cwd=project_path)
    readme = project_path / "README.md"
    if not readme.exists():
        _write(
            readme,
            "\n".join(
                [
                    "# Seed Project",
                    "",
                    "This repository was created by Agentic SDLC Platform smoke mode.",
                    "",
                    f"Requirement: {requirement}",
                    "",
                ]
            ),
        )
    has_head = _run(["git", "rev-parse", "--verify", "HEAD"], cwd=project_path)
    if has_head.returncode != 0:
        _run(["git", "add", "README.md"], cwd=project_path)
        _run(
            [
                "git",
                "-c",
                "user.name=Agentic SDLC",
                "-c",
                "user.email=agentic-sdlc@example.local",
                "commit",
                "-m",
                "chore: seed project",
            ],
            cwd=project_path,
        )


def _status_files(worktree_path: Path) -> list[str]:
    result = _run(["git", "status", "--short"], cwd=worktree_path)
    if result.returncode != 0:
        return []
    files: list[str] = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        files.append(line[3:].strip())
    return files


def _matches_allowed_path(path: str, allowed_patterns: list[str]) -> bool:
    if not allowed_patterns or "**" in allowed_patterns:
        return True
    normalized = path.replace("\\", "/")
    for pattern in allowed_patterns:
        candidate = str(pattern).replace("\\", "/").strip()
        if not candidate:
            continue
        if candidate.endswith("/**") and normalized.startswith(candidate[:-3].rstrip("/") + "/"):
            return True
        if candidate.endswith("*") and normalized.startswith(candidate[:-1]):
            return True
        if normalized == candidate or normalized.startswith(candidate.rstrip("/") + "/"):
            return True
    return False


def _worker_status_files(worktree_path: Path, worker: dict[str, Any]) -> list[str]:
    allowed_paths = [str(path) for path in worker.get("allowed_paths") or []]
    return [
        path
        for path in _status_files(worktree_path)
        if _matches_allowed_path(path, allowed_paths)
    ]


def _looks_like_docs_only_requirement(requirement: str) -> bool:
    normalized = requirement.lower()
    doc_markers = (
        "readme",
        ".md",
        "docs/",
        "documentation",
        "document",
        "文档",
        "说明",
        "介绍",
        "章节",
    )
    code_markers = (
        ".py",
        ".js",
        ".ts",
        ".tsx",
        ".jsx",
        "app/",
        "tests/",
        "api",
        "bug",
        "fix",
        "feature",
        "接口",
        "修复",
        "功能",
        "代码",
    )
    explicit_scope_markers = ("只修改", "只改", "仅修改", "only modify", "only edit")

    has_doc_marker = any(marker in normalized for marker in doc_markers)
    has_code_marker = any(marker in normalized for marker in code_markers)
    has_explicit_scope = any(marker in normalized for marker in explicit_scope_markers)

    return has_doc_marker and (has_explicit_scope or not has_code_marker)


def build_implementation_prompt(requirement: str) -> str:
    sections = [
        "Implement the approved plan in this isolated Git worktree.",
        "",
        "Requirement:",
        requirement,
        "",
        "Global constraints:",
        "- Respect the exact requested scope and file list.",
        "- Keep changes scoped; do not edit unrelated files.",
        "- Do not change the parent repository outside this worktree.",
        "- Report changed files and verification evidence in the final answer.",
    ]

    if _looks_like_docs_only_requirement(requirement):
        sections.extend(
            [
                "",
                "Documentation-only guidance:",
                "- This appears to be a documentation-only task.",
                "- Only modify the requested documentation files.",
                "- If README.md is named, do not edit code, tests, lockfiles, or config files.",
                "- Do not run the full test suite for documentation-only changes.",
                "- Verify with `git diff --check` and `git status --short`.",
                "- Inspect the final diff before responding.",
                "- If code changes are needed, stop and explain why instead of broadening scope.",
            ]
        )
    else:
        sections.extend(
            [
                "",
                "Implementation guidance:",
                "- Run targeted local tests for the files or behavior you changed when possible.",
                "- Use short timeouts for commands that may hang.",
                "- Do not run unrelated full-suite checks unless the change clearly requires them.",
                "- If a verification command times out, report the timeout and continue with scoped checks.",
            ]
        )

    return "\n".join(sections)


@activity.defn
def create_run_record(payload: dict[str, Any]) -> dict[str, Any]:
    with _session() as session:
        run = session.get(WorkflowRun, payload["run_id"])
        if run is None:
            run = WorkflowRun(
                id=payload["run_id"],
                temporal_workflow_id=payload["temporal_workflow_id"],
                requirement=payload["requirement"],
                status="intake",
                repo_url=payload.get("repo_url"),
                project_path=payload.get("project_path"),
            )
            session.add(run)
        _record_step(session, payload["run_id"], "intake", "succeeded", "Run accepted")
        session.commit()
    return payload


@activity.defn
def mark_run_status(payload: dict[str, Any]) -> dict[str, Any]:
    with _session() as session:
        _set_status(session, payload["run_id"], payload["status"])
        _record_step(
            session,
            payload["run_id"],
            payload["status"],
            "succeeded",
            payload.get("summary", payload["status"]),
        )
        session.commit()
    return payload


@activity.defn
def generate_technical_decisions(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    technical_path = _artifact_dir(run_id) / "technical-decisions.md"
    advisor_dir = _artifact_dir(run_id) / "technical-advisor"
    prompt_path = advisor_dir / "prompt.md"
    json_log_path = advisor_dir / "events.jsonl"
    stderr_path = advisor_dir / "stderr.log"
    session_path = advisor_dir / "session.json"
    feedback = payload.get("technical_feedback")
    source = "deterministic_template"
    technical_advisor_thread_id: str | None = None
    exit_code: int | None = None
    cwd = _worker_plan_cwd(payload)

    if settings.codex_dry_run:
        _write(
            technical_path,
            build_technical_decisions_markdown(payload["requirement"], feedback=feedback),
        )
    else:
        source = "codex_technical_advisor"
        prompt = build_technical_advisor_prompt(payload["requirement"], feedback=feedback)
        _write(prompt_path, prompt)
        result = CodexExecRunner().run(
            CodexExecRequest(
                cwd=cwd,
                prompt=prompt,
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                output_last_message_path=technical_path,
                json_log_path=json_log_path,
                stderr_path=stderr_path,
                idle_timeout_seconds=settings.codex_exec_idle_timeout_seconds,
            )
        )
        exit_code = result.exit_code
        technical_advisor_thread_id = extract_thread_id(_read_jsonl_events(json_log_path))
        if exit_code != 0 or not technical_path.read_text(encoding="utf-8", errors="replace").strip():
            source = "codex_technical_advisor_fallback"
            fallback = build_technical_decisions_markdown(payload["requirement"], feedback=feedback)
            _write(
                technical_path,
                "\n".join(
                    [
                        fallback,
                        "",
                        "## Technical Advisor Codex Failure",
                        "",
                        f"- Exit code: {exit_code}",
                        f"- STDERR: {stderr_path}",
                        "",
                    ]
                ),
            )
        _write_json(
            session_path,
            {
                "mode": source,
                "thread_id": technical_advisor_thread_id,
                "cwd": str(cwd),
                "model": settings.codex_model,
                "sandbox": settings.codex_sandbox,
            },
        )
    with _session() as session:
        _set_status(session, run_id, "technical_review")
        if not settings.codex_dry_run:
            session.add(
                CodexCall(
                    id=str(uuid.uuid4()),
                    run_id=run_id,
                    step_id=None,
                    mode="technical_advisor",
                    prompt_path=str(prompt_path),
                    cwd=str(cwd),
                    model=settings.codex_model,
                    sandbox=settings.codex_sandbox,
                    exit_code=exit_code,
                    thread_id=technical_advisor_thread_id,
                    output_path=str(technical_path),
                    changed_files_json=[],
                )
            )
        _record_step(
            session,
            run_id,
            "technical_decisions_generation",
            "succeeded",
            f"Technical decisions generated by {source}",
        )
        _record_artifact(session, run_id, "technical_decisions", technical_path)
        if not settings.codex_dry_run:
            _record_artifact(session, run_id, "technical_advisor_prompt", prompt_path)
            _record_artifact(session, run_id, "technical_advisor_log", json_log_path)
        session.commit()
    return {
        "technical_decisions_path": str(technical_path),
        "technical_decisions_source": source,
        "technical_advisor_thread_id": technical_advisor_thread_id,
        "technical_advisor_prompt_path": str(prompt_path) if prompt_path.exists() else None,
        "technical_advisor_json_log_path": str(json_log_path) if json_log_path.exists() else None,
        "technical_advisor_stderr_path": str(stderr_path) if stderr_path.exists() else None,
    }


@activity.defn
def generate_spec(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    spec_path = _artifact_dir(run_id) / "spec.md"
    feedback = payload.get("spec_feedback")
    content = [
        "# Requirement Spec",
        "",
        "## Original Requirement",
        "",
        payload["requirement"],
        "",
        "## Acceptance Criteria",
        "",
        "- Work must happen in an isolated Git worktree.",
        "- Build, test, review, and deploy gates must record evidence.",
        "- Final output must include an acceptance report.",
        "",
    ]
    if feedback:
        content.extend(["## Approval Feedback", "", str(feedback), ""])
    _write(spec_path, "\n".join(content))
    with _session() as session:
        _set_status(session, run_id, "spec_waiting")
        _record_step(session, run_id, "spec_generation", "succeeded", "Spec artifact generated")
        _record_artifact(session, run_id, "spec", spec_path)
        session.commit()
    return {"spec_path": str(spec_path)}


@activity.defn
def generate_plan(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    plan_path = _artifact_dir(run_id) / "plan.md"
    content = [
        "# Implementation Plan",
        "",
        "1. Prepare an isolated worktree.",
        "2. Run Codex implementation step.",
        "3. Run build, test, review, and deploy gates.",
        "4. Generate acceptance report.",
        "",
        f"Requirement: {payload['requirement']}",
        "",
    ]
    _write(plan_path, "\n".join(content))
    with _session() as session:
        _set_status(session, run_id, "planning")
        _record_step(session, run_id, "plan_generation", "succeeded", "Plan artifact generated")
        _record_artifact(session, run_id, "plan", plan_path)
        session.commit()
    return {"plan_path": str(plan_path)}


def _worker_plan_cwd(payload: dict[str, Any]) -> Path:
    project_path = payload.get("project_path")
    if project_path:
        candidate = Path(str(project_path)).expanduser().resolve()
        if candidate.exists():
            return candidate
    return PROJECT_ROOT


@activity.defn
def generate_worker_plan(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    plan_dir = _artifact_dir(run_id) / "worker-plan"
    plan_dir.mkdir(parents=True, exist_ok=True)
    worker_plan_path = plan_dir / "worker-plan.json"
    worker_plan_markdown_path = plan_dir / "worker-plan.md"
    output_path = plan_dir / "manager-output.md"
    json_log_path = plan_dir / "manager.jsonl"
    stderr_path = plan_dir / "manager.stderr.log"
    prompt_path = plan_dir / "manager-prompt.md"
    source = "deterministic_dry_run"
    manager_thread_id: str | None = None
    warning: str | None = None
    exit_code: int | None = None

    if settings.codex_dry_run:
        plan = build_fallback_worker_plan(payload["requirement"])
        _write(output_path, "Dry-run Manager Agent used deterministic worker planning.\n")
        _write(json_log_path, '{"event":"dry_run_worker_plan"}\n')
        _write(stderr_path, "")
    else:
        source = "manager_codex"
        prompt = build_worker_plan_prompt(payload)
        _write(prompt_path, prompt)
        result = CodexExecRunner().run(
            CodexExecRequest(
                cwd=_worker_plan_cwd(payload),
                prompt=prompt,
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                output_last_message_path=output_path,
                json_log_path=json_log_path,
                stderr_path=stderr_path,
                idle_timeout_seconds=settings.codex_exec_idle_timeout_seconds,
            )
        )
        exit_code = result.exit_code
        manager_thread_id = extract_thread_id(_read_jsonl_events(json_log_path))
        output_text = output_path.read_text(encoding="utf-8", errors="replace") if output_path.exists() else ""
        try:
            plan = parse_worker_plan_response(output_text)
        except (ValueError, json.JSONDecodeError) as exc:
            source = "manager_codex_fallback"
            warning = f"Manager Codex output could not be parsed, fallback plan used: {exc}"
            plan = build_fallback_worker_plan(payload["requirement"])

    plan_payload = {
        "run_id": run_id,
        "requirement": payload["requirement"],
        "source": source,
        "manager_thread_id": manager_thread_id,
        "warning": warning,
        "manager_summary": plan["manager_summary"],
        "workers": plan["workers"],
    }
    _write_json(worker_plan_path, plan_payload)
    _write(worker_plan_markdown_path, worker_plan_to_markdown(plan_payload))

    with _session() as session:
        _set_status(session, run_id, "worker_planning")
        session.query(CodexWorkerTask).filter(CodexWorkerTask.run_id == run_id).delete(
            synchronize_session=False
        )
        persisted_workers: list[dict[str, Any]] = []
        for sequence, worker in enumerate(plan["workers"], start=1):
            task_id = str(uuid.uuid4())
            worker_payload = {
                "id": task_id,
                "sequence": sequence,
                "role": str(worker["role"]),
                "stage": str(worker["stage"]),
                "objective": str(worker["objective"]),
                "allowed_paths": list(worker["allowed_paths"]),
                "depends_on": list(worker["depends_on"]),
                "thread_id": None,
            }
            persisted_workers.append(worker_payload)
            session.add(
                CodexWorkerTask(
                    id=task_id,
                    run_id=run_id,
                    sequence=sequence,
                    role=worker_payload["role"],
                    stage=worker_payload["stage"],
                    status="planned",
                    objective=worker_payload["objective"],
                    allowed_paths_json=worker_payload["allowed_paths"],
                    depends_on_json=worker_payload["depends_on"],
                    worktree_path=None,
                    thread_id=None,
                    last_summary="等待执行",
                )
            )
        if not settings.codex_dry_run:
            session.add(
                CodexCall(
                    id=str(uuid.uuid4()),
                    run_id=run_id,
                    step_id=None,
                    mode="manager_plan",
                    prompt_path=str(prompt_path),
                    cwd=str(_worker_plan_cwd(payload)),
                    model=settings.codex_model,
                    sandbox=settings.codex_sandbox,
                    exit_code=exit_code,
                    thread_id=manager_thread_id,
                    output_path=str(output_path),
                    changed_files_json=[],
                )
            )
        _record_step(
            session,
            run_id,
            "worker_plan_generation",
            "succeeded",
            f"Worker plan generated with {len(plan['workers'])} workers",
        )
        _record_artifact(session, run_id, "worker_plan", worker_plan_path)
        _record_artifact(session, run_id, "worker_plan_markdown", worker_plan_markdown_path)
        session.commit()

    return {
        "worker_plan_path": str(worker_plan_path),
        "worker_plan_markdown_path": str(worker_plan_markdown_path),
        "worker_tasks": persisted_workers,
        "manager_thread_id": manager_thread_id,
        "worker_plan_source": source,
        "worker_plan_warning": warning,
    }


@activity.defn
def prepare_worktree(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    project_path = ensure_project_path_allowed(
        payload.get("project_path") or settings.projects_root / slugify(payload["requirement"], max_length=32),
        settings,
    )
    assert project_path is not None
    project_path = project_path.resolve()
    _ensure_seed_repo(project_path, payload["requirement"])
    session_mode = _effective_codex_session_mode(payload)
    resume_source: CodexResumeSource | None = None
    if session_mode == "resume":
        with _session() as session:
            resume_source = _find_codex_resume_source(session, run_id, project_path)
    if resume_source is not None:
        with _session() as session:
            run = session.get(WorkflowRun, run_id)
            if run is not None:
                run.project_path = str(project_path)
                run.worktree_path = str(resume_source.cwd)
                run.branch_name = resume_source.branch_name
                run.status = "implementing"
            _record_step(
                session,
                run_id,
                "prepare_worktree",
                "succeeded",
                f"Resuming Codex session {resume_source.thread_id} in {resume_source.cwd}",
            )
            session.commit()
        return {
            "project_path": str(project_path),
            "worktree_path": str(resume_source.cwd),
            "branch_name": resume_source.branch_name,
            "codex_session_mode": "resume",
            "codex_resume_thread_id": resume_source.thread_id,
            "codex_resume_source_run_id": resume_source.run_id,
        }
    slug = slugify(payload["requirement"], max_length=40)
    result = GitWorktreeManager().create_worktree(
        project_path=project_path,
        run_id=run_id,
        slug=slug,
        base_ref=payload.get("base_ref") or "HEAD",
    )
    with _session() as session:
        run = session.get(WorkflowRun, run_id)
        if run is not None:
            run.project_path = str(project_path)
            run.worktree_path = str(result.worktree_path)
            run.branch_name = result.branch_name
            run.status = "implementing"
        _record_step(session, run_id, "prepare_worktree", "succeeded", str(result.worktree_path))
        session.commit()
    return {
        "project_path": str(project_path),
        "worktree_path": str(result.worktree_path),
        "branch_name": result.branch_name,
        "codex_session_mode": "fresh",
        "codex_resume_thread_id": None,
        "codex_resume_source_run_id": None,
    }


def _safe_worker_dir_name(sequence: int, role: str) -> str:
    safe_role = "".join(char if char.isalnum() or char in {"_", "-"} else "-" for char in role)
    return f"{sequence:02d}-{safe_role or 'worker'}"


def _worker_artifact_dir(run_id: str, sequence: int, role: str) -> Path:
    return get_settings().artifacts_root / run_id / "codex" / "workers" / _safe_worker_dir_name(
        sequence, role
    )


def _run_requirement(run_id: str) -> str:
    with _session() as session:
        run = session.get(WorkflowRun, run_id)
        if run is None:
            raise ValueError("run not found")
        return str(run.requirement)


def _thread_id_from_worker_artifacts(run_id: str, sequence: int, role: str) -> str | None:
    worker_dir = _worker_artifact_dir(run_id, sequence, role)
    session_payload = _read_json_file(worker_dir / "session.json")
    session_thread_id = session_payload.get("thread_id") or session_payload.get(
        "resumed_from_thread_id"
    )
    if session_thread_id:
        return str(session_thread_id)
    return extract_thread_id(_read_jsonl_events(worker_dir / "events.jsonl"))


def _task_data(task: CodexWorkerTask) -> dict[str, Any]:
    allowed_paths = task.allowed_paths_json if isinstance(task.allowed_paths_json, list) else []
    depends_on = task.depends_on_json if isinstance(task.depends_on_json, list) else []
    return {
        "id": task.id,
        "sequence": task.sequence,
        "role": task.role,
        "stage": task.stage,
        "status": task.status,
        "objective": task.objective,
        "allowed_paths": [str(path) for path in allowed_paths],
        "depends_on": [str(role) for role in depends_on],
        "thread_id": task.thread_id,
    }


def _load_worker_tasks(run_id: str) -> list[dict[str, Any]]:
    with _session() as session:
        tasks = (
            session.query(CodexWorkerTask)
            .filter(CodexWorkerTask.run_id == run_id)
            .order_by(CodexWorkerTask.sequence)
            .all()
        )
        return [_task_data(task) for task in tasks]


def _mark_worker_tasks_running(run_id: str, task_ids: list[str], worktree_path: Path) -> None:
    with _session() as session:
        _set_status(session, run_id, "worker_executing")
        for task_id in task_ids:
            task = session.get(CodexWorkerTask, task_id)
            if task is not None:
                task.status = "running"
                task.worktree_path = str(worktree_path)
                task.last_summary = "正在执行"
        session.commit()


def _record_worker_execution_result(
    run_id: str,
    result: WorkerExecutionResult,
    settings_model: str,
    settings_sandbox: str,
) -> None:
    with _session() as session:
        task = session.get(CodexWorkerTask, result.task_id)
        if task is not None:
            task.status = result.status
            task.thread_id = result.thread_id
            task.worktree_path = str(result.cwd)
            task.last_summary = result.summary
        session.add(
            CodexCall(
                id=str(uuid.uuid4()),
                run_id=run_id,
                step_id=None,
                mode=result.mode,
                prompt_path=str(result.prompt_path) if result.prompt_path else None,
                cwd=str(result.cwd),
                model=settings_model,
                sandbox=settings_sandbox,
                exit_code=result.exit_code,
                thread_id=result.thread_id,
                output_path=str(result.output_path),
                changed_files_json=result.changed_files,
            )
        )
        _record_artifact(session, run_id, "worker_log", result.output_path)
        session.commit()


_BLOCKED_OUTPUT_MARKERS = (
    "STATUS: blocked",
    "STATUS: failed",
    "Blocker:",
    "blocked:",
    "cannot complete",
    "not complete",
    "not completed",
    "still absent",
    "未做代码修改",
    "阻塞",
    "无法完成",
    "没有完成",
    "仍不存在",
)


def _structured_worker_status(summary: str) -> str | None:
    for line in summary.splitlines():
        stripped = line.strip()
        if not stripped.lower().startswith("status:"):
            continue
        value = stripped.split(":", 1)[1].strip().lower()
        if value in {"succeeded", "success", "completed", "done"}:
            return "succeeded"
        if value in {"blocked", "failed", "failure", "error"}:
            return "failed"
    return None


def _is_environment_limited_build_verification_summary(summary: str) -> bool:
    normalized = summary.lower()
    evidence_markers = (
        "验证结果",
        "本轮修复点",
        "已把本地验证链路收敛",
        "可复现",
        "verification evidence",
    )
    passing_markers = (
        "通过",
        "退出码 `0`",
        "exit:0",
        "exit 0",
        "passed",
    )
    environment_markers = (
        "当前沙箱",
        "外部网络",
        "无网络",
        "node_modules",
        "npm install",
        "pnpm install",
        "pnpm build",
        "package-lock",
        ".env.parent-platform",
        "生产打包未在本轮时间窗",
        "完整生产打包",
        "完整 nest 构建",
        "可安装依赖的环境",
    )
    remaining_blocker_markers = (
        "剩余阻塞",
        "下一步",
        "next step",
        "仍没有",
        "还没法",
        "未在本轮时间窗",
    )
    return (
        any(marker in normalized for marker in evidence_markers)
        and any(marker in normalized for marker in passing_markers)
        and any(marker in normalized for marker in environment_markers)
        and any(marker in normalized for marker in remaining_blocker_markers)
    )


def _is_environment_limited_build_verification_worker(worker: dict[str, Any]) -> bool:
    role = str(worker.get("role") or "")
    if role != "build_verification_repair_worker":
        return False
    summary = str(worker.get("last_summary") or "")
    return (
        _structured_worker_status(summary) == "failed"
        and _is_environment_limited_build_verification_summary(summary)
    )


def _classify_worker_status(
    *,
    exit_code: int,
    worker: dict[str, Any],
    summary: str,
    changed_files: list[str],
    dry_run: bool,
) -> str:
    if exit_code != 0:
        return "failed"

    structured = _structured_worker_status(summary)
    if structured:
        if (
            structured == "failed"
            and str(worker.get("role") or "") == "build_verification_repair_worker"
            and _is_environment_limited_build_verification_summary(summary)
        ):
            return "succeeded"
        return structured

    if dry_run:
        return "succeeded"

    normalized = summary.lower()
    if any(marker.lower() in normalized for marker in _BLOCKED_OUTPUT_MARKERS):
        return "failed"

    stage = str(worker.get("stage") or "implementation").strip().lower()
    role = str(worker.get("role") or "").strip().lower()
    if stage == "implementation" and role != "integration_review_worker" and not changed_files:
        return "failed"
    return "succeeded"


def _is_review_worker(worker: dict[str, Any]) -> bool:
    stage = str(worker.get("stage") or "").strip().lower()
    role = str(worker.get("role") or "").strip().lower()
    return "review" in stage or "review" in role


def _worker_path_policy_lines(worker: dict[str, Any]) -> list[str]:
    if _is_review_worker(worker):
        return [
            "Review worker path policy:",
            "- Treat allowed paths as writable/output paths for review artifacts.",
            "- You may read implementation and source files outside allowed paths when needed for review.",
            "- Only modify or write files inside the allowed paths.",
            "- If you need to write outside allowed paths, stop and explain why in your final answer.",
        ]
    return [
        "Path policy:",
        "- Keep changes inside the allowed paths whenever possible.",
        "- If you need a file outside allowed paths, stop and explain why in your final answer.",
    ]


def build_worker_execution_prompt(requirement: str, worker: dict[str, Any]) -> str:
    allowed_paths = worker.get("allowed_paths") or ["**"]
    depends_on = worker.get("depends_on") or []
    depends_lines = [f"- {role}" for role in depends_on] if depends_on else ["- none"]
    path_policy_lines = _worker_path_policy_lines(worker)
    return "\n".join(
        [
            "You are one Codex worker inside a multi-worker Agentic SDLC run.",
            "",
            "Overall requirement:",
            requirement,
            "",
            "Your assigned worker role:",
            str(worker["role"]),
            "",
            "Your objective:",
            str(worker["objective"]),
            "",
            "Execution stage:",
            str(worker.get("stage") or "implementation"),
            "",
            "Allowed paths:",
            *[f"- {path}" for path in allowed_paths],
            "",
            "Depends on:",
            *depends_lines,
            "",
            *path_policy_lines,
            "",
            "Hard constraints:",
            "- Work only inside the current Git worktree.",
            "- Do not revert or overwrite unrelated edits from other workers.",
            "- Run only targeted verification relevant to your assigned objective.",
            "- Report changed files and verification evidence in the final answer.",
            "- Start your final answer with exactly one status line: `STATUS: succeeded`, `STATUS: blocked`, or `STATUS: failed`.",
        ]
    )


def build_worker_continuation_prompt(instruction: str, worker: dict[str, Any]) -> str:
    allowed_paths = worker.get("allowed_paths") or ["**"]
    path_policy_lines = _worker_path_policy_lines(worker)
    return "\n".join(
        [
            "Continue the existing Codex worker conversation for this Agentic SDLC worker.",
            "",
            "Worker role:",
            str(worker["role"]),
            "",
            "Worker objective:",
            str(worker["objective"]),
            "",
            "Allowed paths:",
            *[f"- {path}" for path in allowed_paths],
            "",
            "User continuation instruction:",
            instruction,
            "",
            *path_policy_lines,
            "",
            "Hard constraints:",
            "- Continue from the existing worker thread context.",
            "- Work only inside the existing Git worktree.",
            "- Do not revert or overwrite unrelated edits from other workers.",
            "- Report changed files and verification evidence in the final answer.",
            "- Start your final answer with exactly one status line: `STATUS: succeeded`, `STATUS: blocked`, or `STATUS: failed`.",
        ]
    )


def _worker_task_for_continue(run_id: str, worker_id: str) -> tuple[dict[str, Any], Path]:
    with _session() as session:
        task = session.get(CodexWorkerTask, worker_id)
        if task is None or task.run_id != run_id:
            raise ValueError("worker task not found")
        thread_id = task.thread_id or _thread_id_from_worker_artifacts(
            run_id,
            int(task.sequence),
            str(task.role),
        )
        if not thread_id:
            raise ValueError("worker task has no thread_id to resume")
        worktree = task.worktree_path or (task.run.worktree_path if task.run else None)
        if not worktree:
            raise ValueError("worker task has no worktree_path")
        worktree_path = Path(worktree)
        if not worktree_path.exists():
            raise ValueError(f"worker worktree does not exist: {worktree_path}")
        if task.thread_id != thread_id:
            task.thread_id = thread_id
            session.commit()
        return _task_data(task), worktree_path


def continue_codex_worker_task(run_id: str, worker_id: str, instruction: str) -> dict[str, Any]:
    settings = get_settings()
    worker, worktree_path = _worker_task_for_continue(run_id, worker_id)
    role = str(worker["role"])
    sequence = int(worker["sequence"])
    continuation_id = str(uuid.uuid4())
    worker_dir = _artifact_dir(run_id) / "codex" / "workers" / _safe_worker_dir_name(sequence, role)
    continuation_dir = worker_dir / "continues" / continuation_id
    continuation_dir.mkdir(parents=True, exist_ok=True)
    output_path = continuation_dir / "output.md"
    json_log_path = continuation_dir / "events.jsonl"
    stderr_path = continuation_dir / "stderr.log"
    prompt_path = continuation_dir / "prompt.md"
    session_path = continuation_dir / "session.json"
    resume_thread_id = str(worker["thread_id"])
    prompt = build_worker_continuation_prompt(instruction, worker)
    _write(prompt_path, prompt)

    with _session() as session:
        task = session.get(CodexWorkerTask, worker_id)
        if task is not None:
            task.status = "running"
            task.last_summary = "继续执行中"
        session.commit()

    if settings.codex_dry_run:
        _write(output_path, f"Dry-run worker continuation completed: {role}\n")
        _write(
            json_log_path,
            json.dumps(
                {
                    "type": "item.completed",
                    "item": {
                        "type": "agent_message",
                        "text": f"Dry-run worker continuation completed: {role}",
                    },
                },
                ensure_ascii=False,
            )
            + "\n",
        )
        _write(stderr_path, "")
        exit_code = 0
        thread_id = resume_thread_id
        mode = "worker_continue_dry_run"
    else:
        result = CodexExecRunner().run(
            CodexExecRequest(
                cwd=worktree_path,
                prompt=prompt,
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                output_last_message_path=output_path,
                json_log_path=json_log_path,
                stderr_path=stderr_path,
                idle_timeout_seconds=settings.codex_exec_idle_timeout_seconds,
                resume_thread_id=resume_thread_id,
            )
        )
        exit_code = result.exit_code
        thread_id = extract_thread_id(_read_jsonl_events(json_log_path)) or resume_thread_id
        mode = "worker_continue_resume"

    jsonl_events = _read_jsonl_events(json_log_path)
    changed_files = extract_changed_files(jsonl_events, worktree_path) or _worker_status_files(
        worktree_path,
        worker,
    )
    summary = output_path.read_text(encoding="utf-8", errors="replace") if output_path.exists() else ""
    status = _classify_worker_status(
        exit_code=exit_code,
        worker=worker,
        summary=summary,
        changed_files=changed_files,
        dry_run=settings.codex_dry_run,
    )
    _write_json(
        session_path,
        {
            "mode": "resume",
            "thread_id": thread_id,
            "resumed_from_thread_id": resume_thread_id,
            "cwd": str(worktree_path),
            "role": role,
            "continuation_id": continuation_id,
            "model": settings.codex_model,
            "sandbox": settings.codex_sandbox,
            "trace": _trace_payload(
                run_id,
                task_id=str(worker["id"]),
                worker_role=role,
                status=status,
                step="worker_continue",
                thread_id=thread_id,
                resumed_from_thread_id=resume_thread_id,
            ),
        },
    )

    with _session() as session:
        task = session.get(CodexWorkerTask, worker_id)
        if task is not None:
            task.status = status
            task.thread_id = thread_id
            task.worktree_path = str(worktree_path)
            task.last_summary = summary[:2000]
        session.add(
            CodexCall(
                id=str(uuid.uuid4()),
                run_id=run_id,
                step_id=None,
                mode=mode,
                prompt_path=str(prompt_path),
                cwd=str(worktree_path),
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                exit_code=exit_code,
                thread_id=thread_id,
                output_path=str(output_path),
                changed_files_json=changed_files,
            )
        )
        _record_step(
            session,
            run_id,
            "worker_continue",
            status,
            f"Continued {role} with existing Codex thread",
        )
        _record_artifact(session, run_id, "worker_continue_log", output_path)
        session.commit()

    return {
        "run_id": run_id,
        "worker_id": worker_id,
        "role": role,
        "status": status,
        "thread_id": thread_id,
        "changed_files": changed_files,
        "output_path": str(output_path),
        "json_log_path": str(json_log_path),
        "stderr_path": str(stderr_path),
        "session_path": str(session_path),
        "continuation_id": continuation_id,
    }


def _worker_result_from_task(task: dict[str, Any], worktree_path: Path) -> WorkerExecutionResult | None:
    role = str(task["role"])
    sequence = int(task["sequence"])
    worker_dir = _worker_artifact_dir(str(task["run_id"]), sequence, role) if "run_id" in task else None
    if worker_dir is None:
        return None
    output_path = worker_dir / "output.md"
    json_log_path = worker_dir / "events.jsonl"
    stderr_path = worker_dir / "stderr.log"
    prompt_path = worker_dir / "prompt.md"
    session_path = worker_dir / "session.json"
    summary = output_path.read_text(encoding="utf-8", errors="replace")[:2000] if output_path.exists() else str(task.get("last_summary") or "")
    return WorkerExecutionResult(
        task_id=str(task["id"]),
        sequence=sequence,
        role=role,
        status=str(task["status"]),
        exit_code=0 if str(task["status"]) == "succeeded" else 1,
        thread_id=str(task["thread_id"]) if task.get("thread_id") else None,
        output_path=output_path,
        json_log_path=json_log_path,
        stderr_path=stderr_path,
        prompt_path=prompt_path if prompt_path.exists() else None,
        session_path=session_path,
        cwd=worktree_path,
        changed_files=[],
        summary=summary,
        mode="worker_existing",
    )


def _task_data_with_run_id(task: CodexWorkerTask) -> dict[str, Any]:
    data = _task_data(task)
    data["run_id"] = task.run_id
    data["last_summary"] = task.last_summary
    data["worktree_path"] = task.worktree_path
    data["updated_at"] = task.updated_at
    return data


def _coerce_stale_running_workers(
    session: Session,
    *,
    run_id: str,
    workers: list[dict[str, Any]],
) -> bool:
    stale_seconds = max(0, int(get_settings().codex_worker_stale_seconds))
    if stale_seconds <= 0:
        return False

    changed = False
    now = _now()
    for worker in workers:
        if str(worker.get("status")) != "running":
            continue
        updated_at = worker.get("updated_at")
        if not isinstance(updated_at, datetime):
            continue
        if updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=UTC)
        age_seconds = (now - updated_at.astimezone(UTC)).total_seconds()
        if age_seconds < stale_seconds:
            continue

        task = session.get(CodexWorkerTask, str(worker["id"]))
        if task is None or str(task.status) != "running":
            continue

        role = str(worker.get("role") or "")
        previous_summary = str(task.last_summary or "").strip()
        task.status = "failed"
        task.last_summary = "\n".join(
            [
                "STATUS: blocked",
                "",
                f"Worker `{role}` stale for {int(age_seconds)} seconds; platform marked it failed so the automatic repair pipeline can continue.",
                "This usually means the internal Codex process or a child command is hung, often during build/typecheck on WSL mounted paths.",
                "",
                "Previous running summary:",
                previous_summary or "- no summary recorded",
            ]
        )
        _record_step(
            session,
            run_id,
            "worker_stale_running_recovery",
            "succeeded",
            f"Marked stale running worker {role} as failed after {int(age_seconds)} seconds.",
        )
        changed = True
    return changed


def _harvest_finished_running_worker_artifacts(
    session: Session,
    *,
    run_id: str,
    workers: list[dict[str, Any]],
    worktree_path: Path,
) -> bool:
    changed = False
    for worker in workers:
        if str(worker.get("status")) != "running":
            continue
        role = str(worker.get("role") or "")
        sequence = int(worker.get("sequence") or 0)
        worker_dir = _worker_artifact_dir(run_id, sequence, role)
        output_path = worker_dir / "output.md"
        json_log_path = worker_dir / "events.jsonl"
        if not output_path.exists():
            continue
        summary = output_path.read_text(encoding="utf-8", errors="replace").strip()
        if not _structured_worker_status(summary):
            continue

        task = session.get(CodexWorkerTask, str(worker["id"]))
        if task is None or str(task.status) != "running":
            continue

        jsonl_events = _read_jsonl_events(json_log_path)
        thread_id = extract_thread_id(jsonl_events) or task.thread_id
        changed_files = extract_changed_files(jsonl_events, worktree_path) or _worker_status_files(
            worktree_path,
            worker,
        )
        status = _classify_worker_status(
            exit_code=0,
            worker=worker,
            summary=summary,
            changed_files=changed_files,
            dry_run=get_settings().codex_dry_run,
        )
        task.status = status
        task.thread_id = thread_id
        task.worktree_path = str(worktree_path)
        task.last_summary = summary[:2000]
        session.add(
            CodexCall(
                id=str(uuid.uuid4()),
                run_id=run_id,
                step_id=None,
                mode="worker_artifact_harvest",
                prompt_path=str(worker_dir / "prompt.md") if (worker_dir / "prompt.md").exists() else None,
                cwd=str(worktree_path),
                model=get_settings().codex_model,
                sandbox=get_settings().codex_sandbox,
                exit_code=0 if status == "succeeded" else 1,
                thread_id=thread_id,
                output_path=str(output_path),
                changed_files_json=changed_files,
            )
        )
        _record_step(
            session,
            run_id,
            "worker_artifact_harvest",
            "succeeded",
            f"Recovered finished output for running worker {role}.",
        )
        changed = True
    return changed


def _is_blocked_review_worker(worker: dict[str, Any]) -> bool:
    role = str(worker.get("role") or "")
    stage = str(worker.get("stage") or "")
    if "review" not in role and "review" not in stage and "integration" not in role:
        return False
    summary = str(worker.get("last_summary") or "")
    return _structured_worker_status(summary) == "failed" or any(
        marker.lower() in summary.lower() for marker in _BLOCKED_OUTPUT_MARKERS
    )


def _repair_objective_from_review(worker: dict[str, Any]) -> str:
    review_summary = str(worker.get("last_summary") or "").strip()
    if len(review_summary) > 4000:
        review_summary = review_summary[:4000] + "\n...(truncated)"
    return "\n".join(
        [
            "修复 integration review 指出的闭环阻塞问题，并补齐可验证证据。",
            "",
            "必须处理 review 中列出的真实阻塞项，不能只改文档或只汇报计划。",
            "重点包括：前后端接口契约一致、上传链路一致、后台运营域闭环、业务 smoke/验收脚本、部署健康检查强度。",
            "完成后运行相关测试或构建命令，并在最终回复列出修改文件和验证结果。",
            "",
            "Review blocker 原文：",
            review_summary or "- 未找到 review 摘要，请检查上一轮 integration review 输出。",
        ]
    )


def _is_blocked_fix_worker(worker: dict[str, Any]) -> bool:
    role = str(worker.get("role") or "")
    if role != "closed_loop_fix_worker":
        return False
    summary = str(worker.get("last_summary") or "")
    if _structured_worker_status(summary) != "failed":
        return False
    normalized = summary.lower()
    return any(
        marker in normalized
        for marker in (
            "typescript",
            "tsc",
            "typecheck",
            "build",
            "node_modules",
            ".vue",
            "dependency",
            "dependencies",
            "依赖",
            "构建",
            "编译",
            "验证",
            "无法完成完整",
        )
    )


def _repair_objective_from_blocked_fix(worker: dict[str, Any]) -> str:
    fix_summary = str(worker.get("last_summary") or "").strip()
    if len(fix_summary) > 4000:
        fix_summary = fix_summary[:4000] + "\n...(truncated)"
    return "\n".join(
        [
            "继续接管 closed_loop_fix_worker 已经落地的修复代码，专门解决构建环境、依赖、类型声明和验收脚本阻塞。",
            "",
            "不要重新从零实现业务功能，也不要回滚上一轮 worker 已经写入的业务修复。",
            "必须优先让 api、admin-web、parent-miniapp、shared-contracts 的可用本地验证命令变得可复现。",
            "重点检查 package.json/package-lock 或等价依赖声明、TypeScript/tsconfig、Vue 模块声明、Nest 编译导入错误、smoke/healthcheck 脚本。",
            "完成后运行能在当前环境执行的最强验证；如果仍有外部网络或服务器限制，必须把限制收敛成明确命令和下一步，而不是泛泛汇报。",
            "",
            "Blocked repair worker 原文：",
            fix_summary or "- 未找到 closed_loop_fix_worker 摘要，请检查上一轮修复输出。",
        ]
    )


def _is_failed_final_closure_review_worker(worker: dict[str, Any]) -> bool:
    role = str(worker.get("role") or "")
    if role != "post_build_repair_integration_review_worker" and not role.startswith(
        "final_closure_review_worker_"
    ):
        return False
    summary = str(worker.get("last_summary") or "")
    return _structured_worker_status(summary) == "failed" or any(
        marker.lower() in summary.lower() for marker in _BLOCKED_OUTPUT_MARKERS
    )


def _is_failed_final_closure_fix_worker(worker: dict[str, Any]) -> bool:
    role = str(worker.get("role") or "")
    if not role.startswith("final_closure_fix_worker_"):
        return False
    summary = str(worker.get("last_summary") or "")
    return _structured_worker_status(summary) == "failed" or any(
        marker.lower() in summary.lower() for marker in _BLOCKED_OUTPUT_MARKERS
    )


def _next_final_closure_round(workers: list[dict[str, Any]]) -> int:
    rounds = [0]
    for worker in workers:
        role = str(worker.get("role") or "")
        for prefix in ("final_closure_fix_worker_", "final_closure_review_worker_"):
            if not role.startswith(prefix):
                continue
            suffix = role.removeprefix(prefix)
            if suffix.isdigit():
                rounds.append(int(suffix))
    return max(rounds) + 1


def _repair_objective_from_failed_final_worker(worker: dict[str, Any]) -> str:
    worker_summary = str(worker.get("last_summary") or "").strip()
    if len(worker_summary) > 5000:
        worker_summary = worker_summary[:5000] + "\n...(truncated)"
    role = str(worker.get("role") or "")
    source_label = "Final closure fix worker blocker" if role.startswith("final_closure_fix_worker_") else "Final closure review blocker"
    return "\n".join(
        [
            "继续修复最终闭环复核发现的问题，直到项目具备可构建、可测试、可验收证据。",
            "",
            "必须优先处理复核中明确失败的证据，不要重新从零实现项目，也不要回滚已通过的 worker 改动。",
            "重点包括：API 构建依赖与锁文件、OpenAPI/Smoke 路径一致性、上传与后台登录兼容路径、Docker Compose 在样板环境下可验证、admin-web 构建超时或构建产物问题。",
            "完成后必须运行最强可执行验证，并在最终回复列出修改文件、命令、通过项和剩余阻塞。",
            "",
            f"{source_label} 原文：",
            worker_summary or "- 未找到最终闭环摘要，请检查上一轮 final closure worker 输出。",
        ]
    )


def _repair_objective_from_failed_final_review(worker: dict[str, Any]) -> str:
    return _repair_objective_from_failed_final_worker(worker)


def _append_final_closure_followup_workers(
    session: Session,
    *,
    run_id: str,
    worktree_path: Path,
    workers: list[dict[str, Any]],
    failed_workers: list[dict[str, Any]],
) -> bool:
    if len(failed_workers) != 1:
        return False

    failed_final_worker = failed_workers[0]
    if not (
        _is_failed_final_closure_review_worker(failed_final_worker)
        or _is_failed_final_closure_fix_worker(failed_final_worker)
    ):
        return False

    next_round = _next_final_closure_round(workers)
    fix_role = f"final_closure_fix_worker_{next_round}"
    review_role = f"final_closure_review_worker_{next_round}"
    if any(str(worker.get("role")) in {fix_role, review_role} for worker in workers):
        return False

    max_sequence = max(int(worker["sequence"]) for worker in workers)
    dependency_roles = [
        str(worker["role"])
        for worker in workers
        if str(worker.get("status")) == "succeeded"
        and str(worker.get("role")) != str(failed_final_worker.get("role"))
    ]
    if not dependency_roles:
        dependency_roles = [
            str(worker["role"])
            for worker in workers
            if str(worker.get("role")) != str(failed_final_worker.get("role"))
        ]

    failed_task = session.get(CodexWorkerTask, str(failed_final_worker["id"]))
    if failed_task is not None:
        failed_task.status = "cancelled"
        failed_task.last_summary = "\n".join(
            [
                str(failed_task.last_summary or "").strip(),
                "",
                f"已由最终闭环修复链路第 {next_round} 轮接管：{fix_role} -> {review_role}。",
            ]
        ).strip()

    failed_role = str(failed_final_worker.get("role") or "")
    for worker in workers:
        if not str(worker.get("role") or "").startswith("final_closure_review_worker_"):
            continue
        if failed_role not in [str(role) for role in worker.get("depends_on") or []]:
            continue
        pending_review = session.get(CodexWorkerTask, str(worker["id"]))
        if pending_review is not None and str(pending_review.status) in {"planned", "pending"}:
            pending_review.status = "cancelled"
            pending_review.last_summary = "\n".join(
                [
                    str(pending_review.last_summary or "").strip(),
                    "",
                    f"{failed_role} 未完成，已改由最终闭环修复链路第 {next_round} 轮接管。",
                ]
            ).strip()

    session.add(
        CodexWorkerTask(
            id=str(uuid.uuid4()),
            run_id=run_id,
            sequence=max_sequence + 1,
            role=fix_role,
            stage="implementation",
            status="planned",
            objective=_repair_objective_from_failed_final_worker(failed_final_worker),
            allowed_paths_json=["**"],
            depends_on_json=dependency_roles,
            worktree_path=str(worktree_path),
            thread_id=None,
            last_summary="等待根据最终复核失败项继续修复闭环问题",
        )
    )
    session.add(
        CodexWorkerTask(
            id=str(uuid.uuid4()),
            run_id=run_id,
            sequence=max_sequence + 2,
            role=review_role,
            stage="verification",
            status="planned",
            objective=f"复查 {fix_role} 是否已经解决上一轮最终复核失败项；必须运行/说明构建、测试、OpenAPI/Smoke 和部署配置验证证据。",
            allowed_paths_json=["**"],
            depends_on_json=[fix_role],
            worktree_path=str(worktree_path),
            thread_id=None,
            last_summary="等待自动复审最终闭环修复结果",
        )
    )
    _record_step(
        session,
        run_id,
        "worker_auto_final_closure_repair_plan",
        "succeeded",
        f"Final closure review failed; created {fix_role} and {review_role}.",
    )
    return True


def _append_review_repair_workers(
    session: Session,
    *,
    run_id: str,
    worktree_path: Path,
    workers: list[dict[str, Any]],
    failed_workers: list[dict[str, Any]],
) -> bool:
    if len(failed_workers) != 1 or not _is_blocked_review_worker(failed_workers[0]):
        return False
    if any(
        str(worker.get("role")) in {"closed_loop_fix_worker", "post_repair_integration_review_worker"}
        for worker in workers
    ):
        return False

    failed_review = failed_workers[0]
    max_sequence = max(int(worker["sequence"]) for worker in workers)
    fix_role = "closed_loop_fix_worker"
    rereview_role = "post_repair_integration_review_worker"
    implementation_roles = [
        str(worker["role"])
        for worker in workers
        if str(worker.get("status")) == "succeeded"
        and str(worker.get("stage") or "implementation") == "implementation"
    ]
    if not implementation_roles:
        implementation_roles = [
            str(worker["role"])
            for worker in workers
            if str(worker.get("status")) == "succeeded"
            and str(worker.get("role")) != str(failed_review.get("role"))
        ]

    failed_task = session.get(CodexWorkerTask, str(failed_review["id"]))
    if failed_task is not None:
        failed_task.status = "cancelled"
        failed_task.last_summary = "\n".join(
            [
                str(failed_task.last_summary or "").strip(),
                "",
                "已由自动闭环修复链路接管：closed_loop_fix_worker -> post_repair_integration_review_worker。",
            ]
        ).strip()

    session.add(
        CodexWorkerTask(
            id=str(uuid.uuid4()),
            run_id=run_id,
            sequence=max_sequence + 1,
            role=fix_role,
            stage="implementation",
            status="planned",
            objective=_repair_objective_from_review(failed_review),
            allowed_paths_json=["**"],
            depends_on_json=implementation_roles,
            worktree_path=str(worktree_path),
            thread_id=None,
            last_summary="等待根据 integration review 自动修复闭环问题",
        )
    )
    session.add(
        CodexWorkerTask(
            id=str(uuid.uuid4()),
            run_id=run_id,
            sequence=max_sequence + 2,
            role=rereview_role,
            stage="verification",
            status="planned",
            objective="复查 closed_loop_fix_worker 的修复是否真正解决上一轮 integration review 的阻塞项；必须运行/说明相关验证证据。",
            allowed_paths_json=["**"],
            depends_on_json=[fix_role],
            worktree_path=str(worktree_path),
            thread_id=None,
            last_summary="等待自动复审闭环修复结果",
        )
    )
    _record_step(
        session,
        run_id,
        "worker_auto_repair_plan",
        "succeeded",
        "Integration review blocked; created closed_loop_fix_worker and post_repair_integration_review_worker.",
    )
    return True


def _append_build_verification_repair_workers(
    session: Session,
    *,
    run_id: str,
    worktree_path: Path,
    workers: list[dict[str, Any]],
    failed_workers: list[dict[str, Any]],
) -> bool:
    if len(failed_workers) != 1 or not _is_blocked_fix_worker(failed_workers[0]):
        return False
    if any(
        str(worker.get("role"))
        in {"build_verification_repair_worker", "post_build_repair_integration_review_worker"}
        for worker in workers
    ):
        return False

    failed_fix = failed_workers[0]
    max_sequence = max(int(worker["sequence"]) for worker in workers)
    build_role = "build_verification_repair_worker"
    rereview_role = "post_build_repair_integration_review_worker"

    failed_task = session.get(CodexWorkerTask, str(failed_fix["id"]))
    if failed_task is not None:
        failed_task.status = "cancelled"
        failed_task.last_summary = "\n".join(
            [
                str(failed_task.last_summary or "").strip(),
                "",
                "已由自动构建复验修复链路接管：build_verification_repair_worker -> post_build_repair_integration_review_worker。",
            ]
        ).strip()

    for worker in workers:
        if str(worker.get("role")) != "post_repair_integration_review_worker":
            continue
        pending_review = session.get(CodexWorkerTask, str(worker["id"]))
        if pending_review is not None and str(pending_review.status) in {"planned", "pending"}:
            pending_review.status = "cancelled"
            pending_review.last_summary = "\n".join(
                [
                    str(pending_review.last_summary or "").strip(),
                    "",
                    "closed_loop_fix_worker 被构建/验证阻塞，已改由构建复验修复链路接管。",
                ]
            ).strip()

    session.add(
        CodexWorkerTask(
            id=str(uuid.uuid4()),
            run_id=run_id,
            sequence=max_sequence + 1,
            role=build_role,
            stage="verification_repair",
            status="planned",
            objective=_repair_objective_from_blocked_fix(failed_fix),
            allowed_paths_json=["**"],
            depends_on_json=["closed_loop_fix_worker"],
            worktree_path=str(worktree_path),
            thread_id=None,
            last_summary="等待修复构建/依赖/类型声明阻塞并复验闭环",
        )
    )
    session.add(
        CodexWorkerTask(
            id=str(uuid.uuid4()),
            run_id=run_id,
            sequence=max_sequence + 2,
            role=rereview_role,
            stage="verification",
            status="planned",
            objective="复查 build_verification_repair_worker 是否已让闭环修复具备可构建、可测试、可验收证据；必须运行/说明相关验证证据。",
            allowed_paths_json=["**"],
            depends_on_json=[build_role],
            worktree_path=str(worktree_path),
            thread_id=None,
            last_summary="等待自动复审构建复验修复结果",
        )
    )
    _record_step(
        session,
        run_id,
        "worker_auto_build_repair_plan",
        "succeeded",
        "Closed-loop repair was blocked by build verification; created build_verification_repair_worker and post_build_repair_integration_review_worker.",
    )
    return True


def _release_environment_limited_build_repair(
    session: Session,
    *,
    run: WorkflowRun,
    workers: list[dict[str, Any]],
    failed_workers: list[dict[str, Any]],
) -> bool:
    if len(failed_workers) != 1 or not _is_environment_limited_build_verification_worker(failed_workers[0]):
        return False

    failed_build = failed_workers[0]
    task = session.get(CodexWorkerTask, str(failed_build["id"]))
    if task is not None:
        task.status = "succeeded"
        task.last_summary = "\n".join(
            [
                str(task.last_summary or "").strip(),
                "",
                "平台判定：代码层验证链路已收敛，剩余阻塞属于外部环境前置；继续交给 post_build_repair_integration_review_worker 复核。",
            ]
        ).strip()

    for worker in workers:
        if str(worker.get("role")) != "post_build_repair_integration_review_worker":
            continue
        pending_review = session.get(CodexWorkerTask, str(worker["id"]))
        if pending_review is not None and str(pending_review.status) in {"planned", "pending"}:
            pending_review.last_summary = "\n".join(
                [
                    str(pending_review.last_summary or "").strip(),
                    "",
                    "build_verification_repair_worker 已收敛为环境前置阻塞，允许继续复核。",
                ]
            ).strip()

    run.status = "worker_executing"
    _record_step(
        session,
        str(run.id),
        "worker_environment_limited_release",
        "succeeded",
        "Build verification repair is limited by external environment; released post-build review.",
    )
    return True


def _summary_mentions_resolved_lockfile_blocker(summary: str, worktree_path: Path) -> bool:
    normalized = summary.lower()
    if "package-lock" not in normalized and "lockfile" not in normalized:
        return False
    if "npm" not in normalized and "registry" not in normalized:
        return False
    required_lockfiles = (
        worktree_path / "api" / "package-lock.json",
        worktree_path / "worker" / "package-lock.json",
    )
    return all(
        path.exists() and path.is_file() and path.stat().st_size > 0
        for path in required_lockfiles
    )


def _release_resolved_final_closure_lockfile_blocker(
    session: Session,
    *,
    run: WorkflowRun,
    worktree_path: Path,
    failed_workers: list[dict[str, Any]],
) -> bool:
    if len(failed_workers) != 1:
        return False
    failed_worker = failed_workers[0]
    role = str(failed_worker.get("role") or "")
    if not role.startswith("final_closure_fix_worker_"):
        return False
    summary = str(failed_worker.get("last_summary") or "")
    if not _summary_mentions_resolved_lockfile_blocker(summary, worktree_path):
        return False

    task = session.get(CodexWorkerTask, str(failed_worker["id"]))
    if task is not None:
        task.status = "succeeded"
        task.last_summary = "\n".join(
            [
                str(task.last_summary or "").strip(),
                "",
                "平台判定：上一轮阻塞的 npm 锁文件已存在，锁文件已存在并可交给最终复核 Worker 继续验证。",
            ]
        ).strip()

    run.status = "worker_executing"
    _record_step(
        session,
        str(run.id),
        "worker_resolved_lockfile_release",
        "succeeded",
        f"Released {role}; api/package-lock.json and worker/package-lock.json now exist.",
    )
    return True


@activity.defn
def resume_codex_worker_pipeline(run_id: str) -> dict[str, Any]:
    settings = get_settings()
    auto_repair_created = False
    with _session() as session:
        run = session.get(WorkflowRun, run_id)
        if run is None:
            raise ValueError("run not found")
        worktree_value = run.worktree_path
        if not worktree_value:
            raise ValueError("run has no worktree_path")
        worktree_path = Path(worktree_value)
        if not worktree_path.exists():
            raise ValueError(f"run worktree does not exist: {worktree_path}")
        workers = [
            _task_data_with_run_id(task)
            for task in (
                session.query(CodexWorkerTask)
                .filter(CodexWorkerTask.run_id == run_id)
                .order_by(CodexWorkerTask.sequence)
                .all()
            )
        ]
        if _harvest_finished_running_worker_artifacts(
            session,
            run_id=run_id,
            workers=workers,
            worktree_path=worktree_path,
        ):
            session.commit()
            workers = [
                _task_data_with_run_id(task)
                for task in (
                    session.query(CodexWorkerTask)
                    .filter(CodexWorkerTask.run_id == run_id)
                    .order_by(CodexWorkerTask.sequence)
                    .all()
                )
            ]
        if _coerce_stale_running_workers(session, run_id=run_id, workers=workers):
            session.commit()
            workers = [
                _task_data_with_run_id(task)
                for task in (
                    session.query(CodexWorkerTask)
                    .filter(CodexWorkerTask.run_id == run_id)
                    .order_by(CodexWorkerTask.sequence)
                    .all()
                )
            ]
        failed_workers = [worker for worker in workers if str(worker.get("status")) == "failed"]
        if failed_workers:
            auto_repair_created = _release_resolved_final_closure_lockfile_blocker(
                session,
                run=run,
                worktree_path=worktree_path,
                failed_workers=failed_workers,
            )
            if not auto_repair_created:
                auto_repair_created = _release_environment_limited_build_repair(
                    session,
                    run=run,
                    workers=workers,
                    failed_workers=failed_workers,
                )
            if not auto_repair_created:
                auto_repair_created = _append_review_repair_workers(
                    session,
                    run_id=run_id,
                    worktree_path=worktree_path,
                    workers=workers,
                    failed_workers=failed_workers,
                )
            if not auto_repair_created:
                auto_repair_created = _append_build_verification_repair_workers(
                    session,
                    run_id=run_id,
                    worktree_path=worktree_path,
                    workers=workers,
                    failed_workers=failed_workers,
                )
            if not auto_repair_created:
                auto_repair_created = _append_final_closure_followup_workers(
                    session,
                    run_id=run_id,
                    worktree_path=worktree_path,
                    workers=workers,
                    failed_workers=failed_workers,
                )
            if auto_repair_created:
                session.commit()
                workers = [
                    _task_data_with_run_id(task)
                    for task in (
                        session.query(CodexWorkerTask)
                        .filter(CodexWorkerTask.run_id == run_id)
                        .order_by(CodexWorkerTask.sequence)
                        .all()
                    )
                ]

    if not workers:
        raise ValueError("run has no worker tasks")
    failed_workers = [worker for worker in workers if str(worker.get("status")) == "failed"]
    running_workers = [worker for worker in workers if str(worker.get("status")) == "running"]
    if failed_workers:
        with _session() as session:
            run = session.get(WorkflowRun, run_id)
            if run is not None:
                released = _release_resolved_final_closure_lockfile_blocker(
                    session,
                    run=run,
                    worktree_path=worktree_path,
                    failed_workers=failed_workers,
                )
                if not released:
                    released = _release_environment_limited_build_repair(
                        session,
                        run=run,
                        workers=workers,
                        failed_workers=failed_workers,
                    )
                if released:
                    session.commit()
                    workers = [
                        _task_data_with_run_id(task)
                        for task in (
                            session.query(CodexWorkerTask)
                            .filter(CodexWorkerTask.run_id == run_id)
                            .order_by(CodexWorkerTask.sequence)
                            .all()
                        )
                    ]
                    failed_workers = [worker for worker in workers if str(worker.get("status")) == "failed"]
                    running_workers = [worker for worker in workers if str(worker.get("status")) == "running"]

    if failed_workers or running_workers:
        roles = ", ".join(str(worker["role"]) for worker in failed_workers + running_workers)
        raise ValueError(f"worker tasks are not ready to resume pipeline: {roles}")

    role_to_worker = {str(worker["role"]): worker for worker in workers}
    layers = build_worker_execution_layers(workers)
    results: list[WorkerExecutionResult] = []
    for worker in workers:
        if str(worker.get("status")) == "succeeded":
            existing = _worker_result_from_task(worker, worktree_path)
            if existing is not None:
                results.append(existing)

    executed_results: list[WorkerExecutionResult] = []
    failed_results: list[WorkerExecutionResult] = []
    for layer in layers:
        layer_workers = [
            role_to_worker[role]
            for role in layer
            if str(role_to_worker[role].get("status")) in {"planned", "pending"}
        ]
        if not layer_workers:
            continue
        _mark_worker_tasks_running(run_id, [str(worker["id"]) for worker in layer_workers], worktree_path)
        max_workers = min(len(layer_workers), 4)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(
                    _execute_single_worker,
                    {
                        "run_id": run_id,
                        "requirement": _run_requirement(run_id),
                        "worktree_path": str(worktree_path),
                        "codex_session_mode": settings.codex_session_mode,
                    },
                    worker,
                    worktree_path,
                )
                for worker in layer_workers
            ]
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
                executed_results.append(result)
                _record_worker_execution_result(
                    run_id,
                    result,
                    settings.codex_model,
                    settings.codex_sandbox,
                )
                if result.status != "succeeded":
                    failed_results.append(result)
        if failed_results:
            break

    changed_files: list[str] = []
    for result in results:
        for file in result.changed_files:
            if file not in changed_files:
                changed_files.append(file)
    for file in _status_files(worktree_path):
        if file not in changed_files:
            changed_files.append(file)
    _write_worker_aggregate(run_id, results, changed_files)

    codex_dir = _artifact_dir(run_id) / "codex"
    with _session() as session:
        _set_status(session, run_id, "building" if not failed_results else "failed")
        session.add(
            CodexCall(
                id=str(uuid.uuid4()),
                run_id=run_id,
                step_id=None,
                mode="worker_pipeline_resume",
                prompt_path=None,
                cwd=str(worktree_path),
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                exit_code=0 if not failed_results else 1,
                thread_id=None,
                output_path=str(codex_dir / "implementation-output.md"),
                changed_files_json=changed_files,
            )
        )
        _record_step(
            session,
            run_id,
            "worker_pipeline_resume",
            "succeeded" if not failed_results else "failed",
            f"Resumed {len(executed_results)} planned Codex workers",
        )
        _record_artifact(session, run_id, "log", codex_dir / "implementation-output.md")
        session.commit()

    return {
        "run_id": run_id,
        "status": "failed" if failed_results else "succeeded",
        "worker_execution_count": len(executed_results),
        "worker_execution_layers": layers,
        "changed_files": changed_files,
        "codex_output_path": str(codex_dir / "implementation-output.md"),
        "codex_thread_id": None,
        "codex_session_mode": "worker_pipeline_resume",
        "worker_failed": bool(failed_results),
        "failed_roles": [result.role for result in failed_results],
        "auto_repair_created": auto_repair_created,
    }

def _execute_single_worker(
    payload: dict[str, Any],
    worker: dict[str, Any],
    worktree_path: Path,
) -> WorkerExecutionResult:
    settings = get_settings()
    run_id = payload["run_id"]
    role = str(worker["role"])
    sequence = int(worker["sequence"])
    worker_dir = _artifact_dir(run_id) / "codex" / "workers" / _safe_worker_dir_name(sequence, role)
    worker_dir.mkdir(parents=True, exist_ok=True)
    output_path = worker_dir / "output.md"
    json_log_path = worker_dir / "events.jsonl"
    stderr_path = worker_dir / "stderr.log"
    prompt_path = worker_dir / "prompt.md"
    session_path = worker_dir / "session.json"
    resume_thread_id = (
        str(worker["thread_id"])
        if _effective_codex_session_mode(payload) == "resume" and worker.get("thread_id")
        else None
    )

    if settings.codex_dry_run:
        _write(output_path, f"Dry-run worker completed: {role}\n")
        _write(
            json_log_path,
            json.dumps(
                {
                    "type": "item.completed",
                    "item": {"type": "agent_message", "text": f"Dry-run worker completed: {role}"},
                },
                ensure_ascii=False,
            )
            + "\n",
        )
        _write(stderr_path, "")
        thread_id = None
        exit_code = 0
        mode = "worker_dry_run"
        prompt_file: Path | None = None
        actual_session_mode = "dry_run"
    else:
        prompt = build_worker_execution_prompt(payload["requirement"], worker)
        _write(prompt_path, prompt)
        result = CodexExecRunner().run(
            CodexExecRequest(
                cwd=worktree_path,
                prompt=prompt,
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                output_last_message_path=output_path,
                json_log_path=json_log_path,
                stderr_path=stderr_path,
                idle_timeout_seconds=settings.codex_exec_idle_timeout_seconds,
                resume_thread_id=resume_thread_id,
            )
        )
        exit_code = result.exit_code
        thread_id = extract_thread_id(_read_jsonl_events(json_log_path)) or resume_thread_id
        mode = "worker_exec_resume" if resume_thread_id else "worker_exec"
        prompt_file = prompt_path
        actual_session_mode = "resume" if resume_thread_id else "fresh"

    jsonl_events = _read_jsonl_events(json_log_path)
    changed_files = extract_changed_files(jsonl_events, worktree_path)
    summary = output_path.read_text(encoding="utf-8", errors="replace")[:2000] if output_path.exists() else ""
    status = _classify_worker_status(
        exit_code=exit_code,
        worker=worker,
        summary=summary,
        changed_files=changed_files,
        dry_run=settings.codex_dry_run,
    )
    _write_json(
        session_path,
        {
            "mode": actual_session_mode,
            "thread_id": thread_id,
            "resumed_from_thread_id": resume_thread_id,
            "cwd": str(worktree_path),
            "role": role,
            "model": settings.codex_model,
            "sandbox": settings.codex_sandbox,
            "trace": _trace_payload(
                run_id,
                task_id=str(worker["id"]),
                worker_role=role,
                status=status,
                step="worker_task",
                thread_id=thread_id,
                resumed_from_thread_id=resume_thread_id,
            ),
        },
    )
    return WorkerExecutionResult(
        task_id=str(worker["id"]),
        sequence=sequence,
        role=role,
        status=status,
        exit_code=exit_code,
        thread_id=thread_id,
        output_path=output_path,
        json_log_path=json_log_path,
        stderr_path=stderr_path,
        prompt_path=prompt_file,
        session_path=session_path,
        cwd=worktree_path,
        changed_files=changed_files,
        summary=summary,
        mode=mode,
    )


def _write_worker_aggregate(run_id: str, results: list[WorkerExecutionResult], changed_files: list[str]) -> None:
    codex_dir = _artifact_dir(run_id) / "codex"
    output_path = codex_dir / "implementation-output.md"
    json_log_path = codex_dir / "implementation.jsonl"
    stderr_path = codex_dir / "implementation.stderr.log"
    session_path = codex_dir / "session.json"
    lines = ["# Multi-worker Codex Execution", ""]
    json_lines = []
    stderr_lines = []
    for result in sorted(results, key=lambda item: item.sequence):
        lines.extend(
            [
                f"## {result.sequence}. {result.role}",
                "",
                f"- Status: {result.status}",
                f"- Exit code: {result.exit_code}",
                f"- Thread ID: {result.thread_id or '-'}",
                f"- Output: {result.output_path}",
                "",
                result.summary,
                "",
            ]
        )
        json_lines.append(
            json.dumps(
                {
                    "type": "item.completed",
                    "worker_role": result.role,
                    "item": {
                        "type": "agent_message",
                        "text": f"{result.role}: {result.summary}",
                    },
                },
                ensure_ascii=False,
            )
        )
        stderr_text = result.stderr_path.read_text(encoding="utf-8", errors="replace") if result.stderr_path.exists() else ""
        if stderr_text.strip():
            stderr_lines.append(f"## {result.role}\n{stderr_text}")
    lines.extend(["## Changed Files", "", *(f"- {file}" for file in changed_files), ""])
    _write(output_path, "\n".join(lines))
    _write(json_log_path, "\n".join(json_lines) + ("\n" if json_lines else ""))
    _write(stderr_path, "\n\n".join(stderr_lines))
    _write_json(
        session_path,
        {
            "mode": "worker_pipeline",
            "thread_id": None,
            "trace": _trace_payload(
                run_id,
                status="succeeded" if all(result.status == "succeeded" for result in results) else "failed",
                step="worker_pipeline",
            ),
            "workers": [
                {
                    "role": result.role,
                    "thread_id": result.thread_id,
                    "status": result.status,
                    "output_path": str(result.output_path),
                }
                for result in sorted(results, key=lambda item: item.sequence)
            ],
        },
    )


def _worker_execution_result_to_payload(result: WorkerExecutionResult) -> dict[str, Any]:
    return {
        "task_id": result.task_id,
        "sequence": result.sequence,
        "role": result.role,
        "status": result.status,
        "exit_code": result.exit_code,
        "thread_id": result.thread_id,
        "output_path": str(result.output_path),
        "json_log_path": str(result.json_log_path),
        "stderr_path": str(result.stderr_path),
        "prompt_path": str(result.prompt_path) if result.prompt_path else None,
        "session_path": str(result.session_path),
        "cwd": str(result.cwd),
        "changed_files": result.changed_files,
        "summary": result.summary,
        "mode": result.mode,
    }


def _worker_execution_result_from_payload(payload: dict[str, Any]) -> WorkerExecutionResult:
    prompt_path = payload.get("prompt_path")
    return WorkerExecutionResult(
        task_id=str(payload["task_id"]),
        sequence=int(payload["sequence"]),
        role=str(payload["role"]),
        status=str(payload["status"]),
        exit_code=int(payload["exit_code"]),
        thread_id=str(payload["thread_id"]) if payload.get("thread_id") else None,
        output_path=Path(payload["output_path"]),
        json_log_path=Path(payload["json_log_path"]),
        stderr_path=Path(payload["stderr_path"]),
        prompt_path=Path(prompt_path) if prompt_path else None,
        session_path=Path(payload["session_path"]),
        cwd=Path(payload["cwd"]),
        changed_files=[str(file) for file in payload.get("changed_files") or []],
        summary=str(payload.get("summary") or ""),
        mode=str(payload["mode"]),
    )


@activity.defn
def run_codex_worker_task(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    worktree_path = Path(payload["worktree_path"])
    worker = dict(payload["worker"])
    _mark_worker_tasks_running(run_id, [str(worker["id"])], worktree_path)
    result = _execute_single_worker(payload, worker, worktree_path)
    _record_worker_execution_result(
        run_id,
        result,
        settings.codex_model,
        settings.codex_sandbox,
    )
    return _worker_execution_result_to_payload(result)


@activity.defn
def finalize_codex_worker_tasks(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    worktree_path = Path(payload["worktree_path"])
    layers = payload.get("worker_execution_layers") or []
    results = [
        _worker_execution_result_from_payload(result)
        for result in payload.get("worker_results", [])
        if isinstance(result, dict)
    ]
    failed_results = [result for result in results if result.status != "succeeded"]

    changed_files: list[str] = []
    for result in results:
        for file in result.changed_files:
            if file not in changed_files:
                changed_files.append(file)
    for file in _status_files(worktree_path):
        if file not in changed_files:
            changed_files.append(file)
    _write_worker_aggregate(run_id, results, changed_files)

    codex_dir = _artifact_dir(run_id) / "codex"
    with _session() as session:
        _set_status(session, run_id, "building" if not failed_results else "failed")
        session.add(
            CodexCall(
                id=str(uuid.uuid4()),
                run_id=run_id,
                step_id=None,
                mode="worker_pipeline",
                prompt_path=None,
                cwd=str(worktree_path),
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                exit_code=0 if not failed_results else 1,
                thread_id=None,
                output_path=str(codex_dir / "implementation-output.md"),
                changed_files_json=changed_files,
            )
        )
        _record_step(
            session,
            run_id,
            "worker_implementation",
            "succeeded" if not failed_results else "failed",
            f"Executed {len(results)} Codex workers in {len(layers)} Temporal activity stages",
        )
        _record_artifact(session, run_id, "log", codex_dir / "implementation-output.md")
        session.commit()

    failed_roles = [result.role for result in failed_results]
    return {
        "changed_files": changed_files,
        "codex_output_path": str(codex_dir / "implementation-output.md"),
        "codex_thread_id": None,
        "codex_session_mode": "worker_pipeline",
        "worker_execution_count": len(results),
        "worker_execution_layers": layers,
        "worker_failed": bool(failed_results),
        "failed_roles": failed_roles,
    }


@activity.defn
def run_codex_worker_tasks(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    worktree_path = Path(payload["worktree_path"])
    workers = _load_worker_tasks(run_id)
    if not workers:
        return run_codex_implementation(payload)

    role_to_worker = {worker["role"]: worker for worker in workers}
    layers = build_worker_execution_layers(workers)
    results: list[WorkerExecutionResult] = []
    failed_results: list[WorkerExecutionResult] = []

    for layer in layers:
        layer_workers = [role_to_worker[role] for role in layer]
        _mark_worker_tasks_running(run_id, [str(worker["id"]) for worker in layer_workers], worktree_path)
        max_workers = min(len(layer_workers), 4)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(_execute_single_worker, payload, worker, worktree_path)
                for worker in layer_workers
            ]
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
                _record_worker_execution_result(
                    run_id,
                    result,
                    settings.codex_model,
                    settings.codex_sandbox,
                )
                if result.status != "succeeded":
                    failed_results.append(result)
        if failed_results:
            break

    changed_files: list[str] = []
    for result in results:
        for file in result.changed_files:
            if file not in changed_files:
                changed_files.append(file)
    for file in _status_files(worktree_path):
        if file not in changed_files:
            changed_files.append(file)
    _write_worker_aggregate(run_id, results, changed_files)

    codex_dir = _artifact_dir(run_id) / "codex"
    with _session() as session:
        _set_status(session, run_id, "building" if not failed_results else "failed")
        session.add(
            CodexCall(
                id=str(uuid.uuid4()),
                run_id=run_id,
                step_id=None,
                mode="worker_pipeline",
                prompt_path=None,
                cwd=str(worktree_path),
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                exit_code=0 if not failed_results else 1,
                thread_id=None,
                output_path=str(codex_dir / "implementation-output.md"),
                changed_files_json=changed_files,
            )
        )
        _record_step(
            session,
            run_id,
            "worker_implementation",
            "succeeded" if not failed_results else "failed",
            f"Executed {len(results)} Codex workers in {len(layers)} stages",
        )
        _record_artifact(session, run_id, "log", codex_dir / "implementation-output.md")
        session.commit()

    if failed_results:
        failed_roles = ", ".join(result.role for result in failed_results)
        raise RuntimeError(f"Codex worker tasks failed: {failed_roles}")

    return {
        "changed_files": changed_files,
        "codex_output_path": str(codex_dir / "implementation-output.md"),
        "codex_thread_id": None,
        "codex_session_mode": "worker_pipeline",
        "worker_execution_count": len(results),
        "worker_execution_layers": layers,
    }


@activity.defn
def run_codex_implementation(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    worktree_path = Path(payload["worktree_path"])
    codex_dir = _artifact_dir(run_id) / "codex"
    codex_dir.mkdir(parents=True, exist_ok=True)
    output_path = codex_dir / "implementation-output.md"
    json_log_path = codex_dir / "implementation.jsonl"
    stderr_path = codex_dir / "implementation.stderr.log"
    prompt_path = codex_dir / "implementation-prompt.md"
    session_mode = _effective_codex_session_mode(payload)
    resume_thread_id = (
        str(payload["codex_resume_thread_id"])
        if session_mode == "resume" and payload.get("codex_resume_thread_id")
        else None
    )

    if settings.codex_dry_run:
        _write(
            worktree_path / "implementation-notes.md",
            "\n".join(
                [
                    "# Implementation Notes",
                    "",
                    "Dry-run mode is enabled.",
                    "",
                    f"Requirement: {payload['requirement']}",
                    "",
                ]
            ),
        )
        _write(output_path, "Dry-run Codex implementation completed.\n")
        _write(json_log_path, '{"event":"dry_run_completed"}\n')
        _write(stderr_path, "")
        exit_code = 0
        thread_id = None
        actual_session_mode = "dry_run"
    else:
        prompt = build_implementation_prompt(payload["requirement"])
        _write(prompt_path, prompt)
        result = CodexExecRunner().run(
            CodexExecRequest(
                cwd=worktree_path,
                prompt=prompt,
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                output_last_message_path=output_path,
                json_log_path=json_log_path,
                stderr_path=stderr_path,
                idle_timeout_seconds=settings.codex_exec_idle_timeout_seconds,
                resume_thread_id=resume_thread_id,
            )
        )
        exit_code = result.exit_code
        jsonl_events = _read_jsonl_events(json_log_path)
        thread_id = extract_thread_id(jsonl_events) or resume_thread_id
        actual_session_mode = "resume" if resume_thread_id else "fresh"

    _write_json(
        codex_dir / "session.json",
        {
            "mode": actual_session_mode,
            "thread_id": thread_id,
            "resumed_from_thread_id": resume_thread_id,
            "resumed_from_run_id": payload.get("codex_resume_source_run_id"),
            "cwd": str(worktree_path),
            "model": settings.codex_model,
            "sandbox": settings.codex_sandbox,
            "trace": _trace_payload(
                run_id,
                status="building" if exit_code == 0 else "failed",
                step="implementation",
                thread_id=thread_id,
                resumed_from_thread_id=resume_thread_id,
                resumed_from_run_id=str(payload.get("codex_resume_source_run_id"))
                if payload.get("codex_resume_source_run_id")
                else None,
            ),
        },
    )

    codex_changed_files = extract_changed_files(_read_jsonl_events(json_log_path), worktree_path)
    changed_files = codex_changed_files or _status_files(worktree_path)
    with _session() as session:
        _set_status(session, run_id, "building")
        session.add(
            CodexCall(
                id=str(uuid.uuid4()),
                run_id=run_id,
                step_id=None,
                mode="exec_resume" if resume_thread_id else settings.codex_mode,
                prompt_path=str(prompt_path) if prompt_path.exists() else None,
                cwd=str(worktree_path),
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                exit_code=exit_code,
                thread_id=thread_id,
                output_path=str(output_path),
                changed_files_json=changed_files,
            )
        )
        _record_step(session, run_id, "implementation", "succeeded", "Codex step completed")
        _record_artifact(session, run_id, "log", output_path)
        session.commit()
    return {
        "changed_files": changed_files,
        "codex_output_path": str(output_path),
        "codex_thread_id": thread_id,
        "codex_session_mode": actual_session_mode,
    }


def _record_gate(run_id: str, gate_name: str, passed: bool, log_path: Path, command: str | None) -> None:
    with _session() as session:
        session.add(
            GateResult(
                id=str(uuid.uuid4()),
                run_id=run_id,
                gate_name=gate_name,
                command=command,
                exit_code=0 if passed else 1,
                log_path=str(log_path),
                passed=passed,
            )
        )
        _record_step(
            session,
            run_id,
            f"{gate_name}_gate",
            "succeeded" if passed else "failed",
            f"{gate_name} gate {'passed' if passed else 'failed'}",
        )
        session.commit()


def _load_json_object(path: Path) -> dict[str, Any]:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _package_scripts(project_path: Path) -> dict[str, str]:
    package = _load_json_object(project_path / "package.json")
    scripts = package.get("scripts")
    return {str(key): str(value) for key, value in scripts.items()} if isinstance(scripts, dict) else {}


def _node_package_manager(project_path: Path) -> str:
    package = _load_json_object(project_path / "package.json")
    package_manager = str(package.get("packageManager") or "").lower()
    if package_manager.startswith("pnpm") or (project_path / "pnpm-lock.yaml").exists():
        return "pnpm"
    if package_manager.startswith("yarn") or (project_path / "yarn.lock").exists():
        return "yarn"
    return "npm"


def _install_command(project_path: Path) -> list[str]:
    manager = _node_package_manager(project_path)
    if manager == "pnpm":
        return ["pnpm", "install", "--frozen-lockfile"]
    if manager == "yarn":
        return ["yarn", "install", "--frozen-lockfile"]
    if (project_path / "package-lock.json").exists() or (project_path / "npm-shrinkwrap.json").exists():
        return ["npm", "ci"]
    return ["npm", "install"]


def _script_command(project_path: Path, script: str) -> list[str]:
    manager = _node_package_manager(project_path)
    return [manager, "run", script]


def _candidate_project_from_changed_file(worktree_path: Path, changed_file: str) -> Path | None:
    path = Path(str(changed_file))
    parts = path.parts
    if len(parts) >= 2 and parts[0] == "projects":
        candidate = worktree_path / parts[0] / parts[1]
        if candidate.exists():
            return candidate
    return None


def _resolve_gate_project_path(payload: dict[str, Any]) -> Path:
    worktree_path = Path(payload["worktree_path"])
    for changed_file in payload.get("changed_files") or []:
        candidate = _candidate_project_from_changed_file(worktree_path, str(changed_file))
        if candidate and (
            (candidate / "package.json").exists()
            or (candidate / "pyproject.toml").exists()
            or (candidate / "pytest.ini").exists()
            or (candidate / "pom.xml").exists()
        ):
            return candidate
    if (worktree_path / "package.json").exists() or (worktree_path / "pyproject.toml").exists():
        return worktree_path
    nested_projects = sorted((worktree_path / "projects").glob("*/package.json"))
    if len(nested_projects) == 1:
        return nested_projects[0].parent
    return worktree_path


def _build_gate_commands(project_path: Path) -> list[list[str]]:
    if (project_path / "package.json").exists():
        scripts = _package_scripts(project_path)
        commands = [_install_command(project_path)]
        if "build" in scripts:
            commands.append(_script_command(project_path, "build"))
        return commands
    if (project_path / "pom.xml").exists():
        return [["mvn", "test"], ["mvn", "package"]]
    if (project_path / "pyproject.toml").exists() or (project_path / "pytest.ini").exists():
        return [["pytest"]]
    return []


def _test_gate_commands(project_path: Path) -> list[list[str]]:
    if (project_path / "package.json").exists():
        scripts = _package_scripts(project_path)
        commands: list[list[str]] = []
        if "test" in scripts:
            commands.append(_script_command(project_path, "test"))
        if "typecheck" in scripts:
            commands.append(_script_command(project_path, "typecheck"))
        if "lint" in scripts:
            commands.append(_script_command(project_path, "lint"))
        return commands
    if (project_path / "pom.xml").exists():
        return [["mvn", "test"]]
    if (project_path / "pyproject.toml").exists() or (project_path / "pytest.ini").exists():
        return [["pytest"]]
    return []


def _command_text(command: list[str]) -> str:
    return " ".join(command)


def _run_gate_commands(
    *,
    run_id: str,
    gate_name: str,
    project_path: Path,
    commands: list[list[str]],
) -> tuple[bool, Path, str]:
    log_path = _artifact_dir(run_id) / "logs" / f"{gate_name}-gate.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    command_summary = " && ".join(_command_text(command) for command in commands)
    runner = CommandRunner()
    passed = True
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"Gate: {gate_name}\n")
        log.write(f"Target project: {project_path}\n")
        if not commands:
            log.write("No matching commands discovered for this project.\n")
            return True, log_path, ""
        for index, command in enumerate(commands, start=1):
            stdout_path = log_path.with_name(f"{gate_name}-command-{index}.stdout.log")
            stderr_path = log_path.with_name(f"{gate_name}-command-{index}.stderr.log")
            stdout_path.parent.mkdir(parents=True, exist_ok=True)
            stderr_path.parent.mkdir(parents=True, exist_ok=True)
            log.write(f"$ {_command_text(command)}\n")
            result = runner.run(
                command,
                cwd=project_path,
                stdout_path=stdout_path,
                stderr_path=stderr_path,
                timeout_seconds=get_settings().deploy_timeout_seconds,
            )
            log.write(f"exit_code={result.exit_code}\n")
            log.write(f"stdout={stdout_path}\n")
            log.write(f"stderr={stderr_path}\n\n")
            if result.exit_code != 0:
                passed = False
                break
    return passed, log_path, command_summary


@activity.defn
def generate_deployment_plan(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    target = deployment_target_from_settings(settings)
    plan_path = _artifact_dir(run_id) / "deployment-plan.md"
    changed_files = [str(path) for path in payload.get("changed_files") or []]
    worktree_path = Path(payload.get("worktree_path") or ".")
    _write(
        plan_path,
        build_deployment_plan_markdown(
            run_id=run_id,
            requirement=payload["requirement"],
            target=target,
            worktree_path=worktree_path,
            changed_files=changed_files,
        ),
    )
    with _session() as session:
        _record_step(session, run_id, "deployment_plan", "succeeded", "Deployment plan generated")
        _record_artifact(session, run_id, "deployment_plan", plan_path)
        session.commit()
    return {
        "deployment_plan_path": str(plan_path),
        "deploy_enabled": settings.deploy_enabled,
        "deploy_require_approval": settings.deploy_require_approval,
        "deploy_target_host": target.host,
        "deploy_target_port": target.port,
        "deploy_public_url": target.public_url,
    }


@activity.defn
def run_build_gate(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    project_path = _resolve_gate_project_path(payload)
    passed, log_path, command = _run_gate_commands(
        run_id=run_id,
        gate_name="build",
        project_path=project_path,
        commands=_build_gate_commands(project_path),
    )
    _record_gate(run_id, "build", passed, log_path, command)
    return {
        "build_passed": passed,
        "build_log_path": str(log_path),
        "gate_project_path": str(project_path),
    }


@activity.defn
def run_test_gate(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    project_path = _resolve_gate_project_path(payload)
    passed, log_path, command = _run_gate_commands(
        run_id=run_id,
        gate_name="test",
        project_path=project_path,
        commands=_test_gate_commands(project_path),
    )
    _record_gate(run_id, "test", passed, log_path, command)
    return {
        "test_passed": passed,
        "test_log_path": str(log_path),
        "gate_project_path": str(project_path),
    }


@activity.defn
def run_review_gate(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    review_path = _artifact_dir(run_id) / "review.md"
    write_review_stub(review_path, payload.get("changed_files", []))
    _record_gate(run_id, "review", True, review_path, "dry-run")
    with _session() as session:
        _record_artifact(session, run_id, "report", review_path)
        session.commit()
    return {"review_passed": True, "review_path": str(review_path)}


def _requirement_contains(requirement: str, markers: tuple[str, ...]) -> bool:
    normalized = requirement.lower()
    return any(marker.lower() in normalized for marker in markers)


def _openapi_paths(project_path: Path) -> set[str]:
    for path in [project_path / "api" / "openapi.json", project_path / "openapi.json"]:
        document = _load_json_object(path)
        paths = document.get("paths")
        if isinstance(paths, dict):
            return {str(item) for item in paths}
    return set()


def _admin_frontend_package(project_path: Path) -> Path | None:
    for relative_path in ("apps/admin/package.json", "admin-web/package.json"):
        package_path = project_path / relative_path
        if package_path.exists():
            return package_path
    return None


def _acceptance_failures(payload: dict[str, Any], project_path: Path) -> list[str]:
    requirement = str(payload.get("requirement") or "")
    failures: list[str] = []
    project_name = project_path.name.lower()
    is_tutor_platform = "家教" in requirement or project_name == "tutor-platform"

    needs_admin = _requirement_contains(
        requirement,
        ("管理后台", "后台范围", "管理员登录", "Element Plus", "Vue 3"),
    )
    if needs_admin:
        admin_package = _admin_frontend_package(project_path)
        if admin_package is None:
            failures.append("apps/admin/package.json")
        else:
            admin_package_json = _load_json_object(admin_package)
            dependency_text = json.dumps(
                {
                    "dependencies": admin_package_json.get("dependencies", {}),
                    "devDependencies": admin_package_json.get("devDependencies", {}),
                },
                ensure_ascii=False,
            )
            if "vue" not in dependency_text.lower():
                failures.append("apps/admin dependencies include vue")
            if "element-plus" not in dependency_text.lower():
                failures.append("apps/admin dependencies include element-plus")

    needs_weapp_api = _requirement_contains(requirement, ("微信", "小程序")) and _requirement_contains(
        requirement,
        ("前后端", "后端", "api", "接口", "完整项目"),
    )
    if needs_weapp_api and not (project_path / "weapp" / "services" / "api-client.js").exists():
        failures.append("weapp/services/api-client.js")

    if is_tutor_platform:
        paths = _openapi_paths(project_path)
        required_paths = {
            "/home",
            "/tutors",
            "/tutors/{tutorId}",
            "/needs",
            "/orders",
            "/orders/{orderId}",
            "/orders/{orderId}/reviews",
            "/tutor-applications/me",
        }
        missing_paths = sorted(required_paths - paths)
        if missing_paths:
            failures.append(f"api/openapi missing paths: {', '.join(missing_paths)}")

    needs_upload = _requirement_contains(requirement, ("上传", "cos", "minio", "证书", "头像"))
    if needs_upload:
        paths = _openapi_paths(project_path)
        if not any(path.startswith("/uploads") for path in paths):
            failures.append("api upload endpoint")

    return failures


@activity.defn
def run_acceptance_gate(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    project_path = _resolve_gate_project_path(payload)
    failures = _acceptance_failures(payload, project_path)
    passed = not failures
    log_path = _artifact_dir(run_id) / "logs" / "acceptance-gate.log"
    lines = [
        "Gate: acceptance",
        f"Target project: {project_path}",
        f"Passed: {passed}",
        "",
        "Failures:",
        *(f"- {failure}" for failure in failures),
        "",
    ]
    _write(log_path, "\n".join(lines))
    _record_gate(run_id, "acceptance", passed, log_path, "product-acceptance")
    return {
        "acceptance_passed": passed,
        "acceptance_log_path": str(log_path),
        "acceptance_failures": failures,
        "gate_project_path": str(project_path),
    }


@activity.defn
def run_deploy_gate(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    log_path = _artifact_dir(run_id) / "logs" / "deploy-gate.log"
    if not settings.deploy_enabled:
        _write(log_path, "No deployment required for local platform smoke run.\n")
        _record_gate(run_id, "deploy", True, log_path, "no-deploy-required")
        return {
            "deploy_passed": True,
            "deploy_log_path": str(log_path),
            "deploy_mode": "disabled",
            "deploy_public_url": payload.get("deploy_public_url"),
        }

    target = deployment_target_from_settings(settings)
    worktree_path = Path(payload["worktree_path"])
    commands = remote_deploy_commands(
        target=target,
        requirement=payload["requirement"],
        run_id=run_id,
        worktree_path=worktree_path,
    )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    passed = True
    command_summaries: list[str] = []
    runner = CommandRunner()
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"Deploy target: {target.remote}:{target.port}\n")
        log.write(f"Health URL: {target.public_url}\n\n")
        for index, command in enumerate(commands, start=1):
            stdout_path = log_path.with_name(f"deploy-command-{index}.stdout.log")
            stderr_path = log_path.with_name(f"deploy-command-{index}.stderr.log")
            command_summaries.append(" ".join(command[:3]))
            log.write(f"$ {' '.join(command)}\n")
            result = runner.run(
                command,
                cwd=worktree_path,
                stdout_path=stdout_path,
                stderr_path=stderr_path,
                timeout_seconds=settings.deploy_timeout_seconds,
            )
            log.write(f"exit_code={result.exit_code}\n")
            log.write(f"stdout={stdout_path}\n")
            log.write(f"stderr={stderr_path}\n\n")
            if result.exit_code != 0:
                passed = False
                break
    _record_gate(run_id, "deploy", passed, log_path, " && ".join(command_summaries))
    return {
        "deploy_passed": passed,
        "deploy_log_path": str(log_path),
        "deploy_mode": "remote",
        "deploy_public_url": target.public_url,
    }


@activity.defn
def generate_pr_review_draft(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    pr_path = _artifact_dir(run_id) / "pr-review.md"
    changed_files = [str(file) for file in payload.get("changed_files", [])]
    gate_failed_count = sum(
        1
        for passed in [
            payload.get("build_passed"),
            payload.get("test_passed"),
            payload.get("review_passed"),
            payload.get("acceptance_passed"),
            payload.get("deploy_passed"),
        ]
        if passed is False
    )
    gate_passed_count = sum(
        1
        for passed in [
            payload.get("build_passed"),
            payload.get("test_passed"),
            payload.get("review_passed"),
            payload.get("acceptance_passed"),
            payload.get("deploy_passed"),
        ]
        if passed is True
    )
    draft = PullRequestDraft(
        run_id=run_id,
        requirement=payload["requirement"],
        branch_name=payload.get("branch_name"),
        base_ref=payload.get("base_ref") or "HEAD",
        changed_files=changed_files,
        gate_passed_count=gate_passed_count,
        gate_failed_count=gate_failed_count,
    )
    _write(pr_path, build_pr_review_markdown(draft))
    with _session() as session:
        _record_artifact(session, run_id, "pr_review", pr_path)
        _record_step(session, run_id, "pr_review_draft", "succeeded", "PR review draft generated")
        session.commit()
    return {"pr_review_path": str(pr_path)}


@activity.defn
def generate_acceptance_report(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    report_path = _artifact_dir(run_id) / "acceptance-report.md"
    content = [
        "# Acceptance Report",
        "",
        f"Run ID: {run_id}",
        f"Branch: {payload.get('branch_name')}",
        f"Worktree: {payload.get('worktree_path')}",
        "",
        "## Requirement",
        "",
        payload["requirement"],
        "",
        "## Gate Results",
        "",
        f"- Build: {payload.get('build_passed')}",
        f"- Test: {payload.get('test_passed')}",
        f"- Review: {payload.get('review_passed')}",
        f"- Product Acceptance: {payload.get('acceptance_passed')}",
        f"- Deploy: {payload.get('deploy_passed')}",
        "",
        "## Acceptance Failures",
        "",
        *(
            f"- {item}"
            for item in (payload.get("acceptance_failures") or ["None"])
        ),
        "",
        "## Changed Files",
        "",
        *(f"- {item}" for item in payload.get("changed_files", [])),
        "",
        "## Known Limitations",
        "",
        "- Local smoke mode uses CODEX_DRY_RUN=true by default.",
        "",
    ]
    _write(report_path, "\n".join(content))
    with _session() as session:
        _record_step(
            session,
            run_id,
            "acceptance_report",
            "succeeded",
            "Acceptance report generated",
        )
        _record_artifact(session, run_id, "report", report_path)
        session.commit()
    return {"acceptance_report_path": str(report_path)}


@activity.defn
def archive_run(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    with _session() as session:
        _set_status(session, run_id, "completed")
        _record_step(session, run_id, "archive", "succeeded", "Run archived")
        session.commit()
    return {"run_id": run_id, "status": "completed"}
