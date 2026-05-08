from __future__ import annotations

import hashlib
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session
from temporalio import activity

from app.core.config import get_settings
from app.db.models import Artifact, CodexCall, GateResult, WorkflowRun, WorkflowStep
from app.db.session import get_engine, init_db
from app.gates.review_gate import write_review_stub
from app.runners.codex_exec import CodexExecRequest, CodexExecRunner
from app.runners.git_worktree import GitWorktreeManager, slugify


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


@activity.defn
def prepare_worktree(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    run_id = payload["run_id"]
    project_path = Path(
        payload.get("project_path")
        or settings.projects_root / slugify(payload["requirement"], max_length=32)
    ).resolve()
    _ensure_seed_repo(project_path, payload["requirement"])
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
    else:
        prompt = (
            "Implement the approved plan in this worktree. "
            "Keep changes scoped, run local tests when possible, and report changed files."
        )
        result = CodexExecRunner().run(
            CodexExecRequest(
                cwd=worktree_path,
                prompt=prompt,
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                output_last_message_path=output_path,
                json_log_path=json_log_path,
                stderr_path=stderr_path,
            )
        )
        exit_code = result.exit_code

    changed_files = _status_files(worktree_path)
    with _session() as session:
        _set_status(session, run_id, "building")
        session.add(
            CodexCall(
                id=str(uuid.uuid4()),
                run_id=run_id,
                step_id=None,
                mode=settings.codex_mode,
                prompt_path=None,
                cwd=str(worktree_path),
                model=settings.codex_model,
                sandbox=settings.codex_sandbox,
                exit_code=exit_code,
                thread_id=None,
                output_path=str(output_path),
                changed_files_json=changed_files,
            )
        )
        _record_step(session, run_id, "implementation", "succeeded", "Codex step completed")
        _record_artifact(session, run_id, "log", output_path)
        session.commit()
    return {"changed_files": changed_files, "codex_output_path": str(output_path)}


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

