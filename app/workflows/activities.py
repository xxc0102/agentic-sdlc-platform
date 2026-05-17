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
from app.runners.git_worktree import GitWorktreeManager, slugify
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


def build_worker_execution_prompt(requirement: str, worker: dict[str, Any]) -> str:
    allowed_paths = worker.get("allowed_paths") or ["**"]
    depends_on = worker.get("depends_on") or []
    depends_lines = [f"- {role}" for role in depends_on] if depends_on else ["- none"]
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
            "Hard constraints:",
            "- Work only inside the current Git worktree.",
            "- Keep changes inside the allowed paths whenever possible.",
            "- Do not revert or overwrite unrelated edits from other workers.",
            "- If you need a file outside allowed paths, stop and explain why in your final answer.",
            "- Run only targeted verification relevant to your assigned objective.",
            "- Report changed files and verification evidence in the final answer.",
        ]
    )


def build_worker_continuation_prompt(instruction: str, worker: dict[str, Any]) -> str:
    allowed_paths = worker.get("allowed_paths") or ["**"]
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
            "Hard constraints:",
            "- Continue from the existing worker thread context.",
            "- Work only inside the existing Git worktree.",
            "- Keep changes inside the allowed paths whenever possible.",
            "- Do not revert or overwrite unrelated edits from other workers.",
            "- Report changed files and verification evidence in the final answer.",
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
                resume_thread_id=resume_thread_id,
            )
        )
        exit_code = result.exit_code
        thread_id = extract_thread_id(_read_jsonl_events(json_log_path)) or resume_thread_id
        mode = "worker_continue_resume"

    jsonl_events = _read_jsonl_events(json_log_path)
    changed_files = extract_changed_files(jsonl_events, worktree_path) or _status_files(worktree_path)
    status = "succeeded" if exit_code == 0 else "failed"
    summary = output_path.read_text(encoding="utf-8", errors="replace") if output_path.exists() else ""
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
    status = "succeeded" if exit_code == 0 else "failed"
    summary = output_path.read_text(encoding="utf-8", errors="replace")[:2000] if output_path.exists() else ""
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


@activity.defn
def run_build_gate(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    log_path = _artifact_dir(run_id) / "logs" / "build-gate.log"
    _write(log_path, "Build gate passed in local dry-run mode.\n")
    _record_gate(run_id, "build", True, log_path, "dry-run")
    return {"build_passed": True, "build_log_path": str(log_path)}


@activity.defn
def run_test_gate(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    log_path = _artifact_dir(run_id) / "logs" / "test-gate.log"
    _write(log_path, "Test gate passed in local dry-run mode.\n")
    _record_gate(run_id, "test", True, log_path, "dry-run")
    return {"test_passed": True, "test_log_path": str(log_path)}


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


@activity.defn
def run_deploy_gate(payload: dict[str, Any]) -> dict[str, Any]:
    run_id = payload["run_id"]
    log_path = _artifact_dir(run_id) / "logs" / "deploy-gate.log"
    _write(log_path, "No deployment required for local platform smoke run.\n")
    _record_gate(run_id, "deploy", True, log_path, "no-deploy-required")
    return {"deploy_passed": True, "deploy_log_path": str(log_path)}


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
        f"- Deploy: {payload.get('deploy_passed')}",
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
