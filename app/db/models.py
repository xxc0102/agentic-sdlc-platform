from __future__ import annotations

from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    event,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.db.schema import (
    APPROVAL_STATUS_ENUM,
    GATE_STATUS_ENUM,
    RUN_STATUS_ENUM,
    STEP_STATUS_ENUM,
    WORKER_STATUS_ENUM,
    ApprovalStatus,
    GateStatus,
    RunStatus,
    StepStatus,
    WorkerStatus,
    approval_status_for_run_status,
    build_artifact_metadata,
    gate_status_for_passed,
    normalize_gate_status,
    normalize_optional_text,
    normalize_required_text,
    normalize_run_status,
    normalize_step_status,
    normalize_worker_status,
)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class WorkflowRun(Base, TimestampMixin):
    __tablename__ = "workflow_runs"
    __table_args__ = (
        CheckConstraint("trim(id) <> ''", name="ck_workflow_runs_id_not_blank"),
        CheckConstraint(
            "trim(temporal_workflow_id) <> ''",
            name="ck_workflow_runs_temporal_workflow_id_not_blank",
        ),
        Index("ix_workflow_runs_status_created_at", "status", "created_at"),
        Index("ix_workflow_runs_approval_status_updated_at", "approval_status", "updated_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    temporal_workflow_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    requirement: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[RunStatus] = mapped_column(RUN_STATUS_ENUM, default=RunStatus.INTAKE, nullable=False)
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        APPROVAL_STATUS_ENUM,
        default=ApprovalStatus.NOT_REQUESTED,
        nullable=False,
    )
    repo_url: Mapped[str | None] = mapped_column(Text)
    project_path: Mapped[str | None] = mapped_column(Text)
    worktree_path: Mapped[str | None] = mapped_column(Text)
    branch_name: Mapped[str | None] = mapped_column(Text)

    steps: Mapped[list[WorkflowStep]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    codex_calls: Mapped[list[CodexCall]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    worker_tasks: Mapped[list[CodexWorkerTask]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    gate_results: Mapped[list[GateResult]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    artifacts: Mapped[list[Artifact]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class WorkflowStep(Base):
    __tablename__ = "workflow_steps"
    __table_args__ = (
        CheckConstraint("trim(id) <> ''", name="ck_workflow_steps_id_not_blank"),
        CheckConstraint("trim(name) <> ''", name="ck_workflow_steps_name_not_blank"),
        CheckConstraint("attempt >= 1", name="ck_workflow_steps_attempt_positive"),
        Index("ix_workflow_steps_run_name_started_at", "run_id", "name", "started_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("workflow_runs.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[StepStatus] = mapped_column(STEP_STATUS_ENUM, nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    started_at: Mapped[object | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[object | None] = mapped_column(DateTime(timezone=True))
    summary: Mapped[str | None] = mapped_column(Text)

    run: Mapped[WorkflowRun] = relationship(back_populates="steps")


class CodexCall(Base):
    __tablename__ = "codex_calls"
    __table_args__ = (
        CheckConstraint("trim(id) <> ''", name="ck_codex_calls_id_not_blank"),
        CheckConstraint("trim(mode) <> ''", name="ck_codex_calls_mode_not_blank"),
        CheckConstraint("trim(cwd) <> ''", name="ck_codex_calls_cwd_not_blank"),
        Index("ix_codex_calls_run_created_at", "run_id", "created_at"),
        Index("ix_codex_calls_thread_id_created_at", "thread_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("workflow_runs.id"), nullable=False)
    step_id: Mapped[str | None] = mapped_column(ForeignKey("workflow_steps.id"))
    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    prompt_path: Mapped[str | None] = mapped_column(Text)
    cwd: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str | None] = mapped_column(String(128))
    sandbox: Mapped[str | None] = mapped_column(String(128))
    exit_code: Mapped[int | None] = mapped_column(Integer)
    thread_id: Mapped[str | None] = mapped_column(Text)
    output_path: Mapped[str | None] = mapped_column(Text)
    changed_files_json: Mapped[object | None] = mapped_column(JSON)
    created_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    run: Mapped[WorkflowRun] = relationship(back_populates="codex_calls")


class CodexWorkerTask(Base, TimestampMixin):
    __tablename__ = "codex_worker_tasks"
    __table_args__ = (
        CheckConstraint("trim(id) <> ''", name="ck_codex_worker_tasks_id_not_blank"),
        CheckConstraint("sequence >= 1", name="ck_codex_worker_tasks_sequence_positive"),
        CheckConstraint("trim(role) <> ''", name="ck_codex_worker_tasks_role_not_blank"),
        CheckConstraint("trim(stage) <> ''", name="ck_codex_worker_tasks_stage_not_blank"),
        CheckConstraint("trim(objective) <> ''", name="ck_codex_worker_tasks_objective_not_blank"),
        UniqueConstraint("run_id", "sequence", name="uq_codex_worker_tasks_run_sequence"),
        UniqueConstraint("run_id", "role", name="uq_codex_worker_tasks_run_role"),
        Index("ix_codex_worker_tasks_run_sequence", "run_id", "sequence"),
        Index("ix_codex_worker_tasks_status_updated_at", "status", "updated_at"),
        Index("ix_codex_worker_tasks_thread_id", "thread_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("workflow_runs.id"), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    role: Mapped[str] = mapped_column(String(128), nullable=False)
    stage: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[WorkerStatus] = mapped_column(
        WORKER_STATUS_ENUM,
        default=WorkerStatus.PLANNED,
        nullable=False,
    )
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    allowed_paths_json: Mapped[object] = mapped_column(JSON, nullable=False)
    depends_on_json: Mapped[object] = mapped_column(JSON, nullable=False)
    worktree_path: Mapped[str | None] = mapped_column(Text)
    thread_id: Mapped[str | None] = mapped_column(Text)
    last_summary: Mapped[str | None] = mapped_column(Text)

    run: Mapped[WorkflowRun] = relationship(back_populates="worker_tasks")


class GateResult(Base):
    __tablename__ = "gate_results"
    __table_args__ = (
        CheckConstraint("trim(id) <> ''", name="ck_gate_results_id_not_blank"),
        CheckConstraint("trim(gate_name) <> ''", name="ck_gate_results_gate_name_not_blank"),
        Index("ix_gate_results_run_gate_created_at", "run_id", "gate_name", "created_at"),
        Index("ix_gate_results_status_created_at", "status", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("workflow_runs.id"), nullable=False)
    gate_name: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[GateStatus] = mapped_column(
        GATE_STATUS_ENUM,
        default=GateStatus.PENDING,
        nullable=False,
    )
    command: Mapped[str | None] = mapped_column(Text)
    exit_code: Mapped[int | None] = mapped_column(Integer)
    log_path: Mapped[str | None] = mapped_column(Text)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    run: Mapped[WorkflowRun] = relationship(back_populates="gate_results")


class Artifact(Base):
    __tablename__ = "artifacts"
    __table_args__ = (
        CheckConstraint("trim(id) <> ''", name="ck_artifacts_id_not_blank"),
        CheckConstraint("trim(kind) <> ''", name="ck_artifacts_kind_not_blank"),
        CheckConstraint("trim(path) <> ''", name="ck_artifacts_path_not_blank"),
        CheckConstraint("length(sha256) = 64", name="ck_artifacts_sha256_length"),
        Index("ix_artifacts_run_kind_created_at", "run_id", "kind", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("workflow_runs.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    path: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[object] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    run: Mapped[WorkflowRun] = relationship(back_populates="artifacts")


def _normalize_run(target: WorkflowRun) -> None:
    target.id = normalize_required_text(target.id, field_name="workflow_runs.id")
    target.temporal_workflow_id = normalize_required_text(
        target.temporal_workflow_id,
        field_name="workflow_runs.temporal_workflow_id",
    )
    target.requirement = normalize_required_text(
        target.requirement,
        field_name="workflow_runs.requirement",
    )
    target.status = normalize_run_status(target.status)
    target.approval_status = approval_status_for_run_status(
        target.status,
        current=target.approval_status,
    )
    target.repo_url = normalize_optional_text(target.repo_url)
    target.project_path = normalize_optional_text(target.project_path)
    target.worktree_path = normalize_optional_text(target.worktree_path)
    target.branch_name = normalize_optional_text(target.branch_name)


def _normalize_step(target: WorkflowStep) -> None:
    target.id = normalize_required_text(target.id, field_name="workflow_steps.id")
    target.name = normalize_required_text(target.name, field_name="workflow_steps.name")
    target.status = normalize_step_status(target.status)
    if target.summary is not None:
        target.summary = normalize_optional_text(target.summary)


def _normalize_call(target: CodexCall) -> None:
    target.id = normalize_required_text(target.id, field_name="codex_calls.id")
    target.mode = normalize_required_text(target.mode, field_name="codex_calls.mode")
    target.cwd = normalize_required_text(target.cwd, field_name="codex_calls.cwd")
    target.prompt_path = normalize_optional_text(target.prompt_path)
    target.model = normalize_optional_text(target.model)
    target.sandbox = normalize_optional_text(target.sandbox)
    target.thread_id = normalize_optional_text(target.thread_id)
    target.output_path = normalize_optional_text(target.output_path)


def _normalize_worker_task(target: CodexWorkerTask) -> None:
    target.id = normalize_required_text(target.id, field_name="codex_worker_tasks.id")
    target.role = normalize_required_text(target.role, field_name="codex_worker_tasks.role")
    target.stage = normalize_required_text(target.stage, field_name="codex_worker_tasks.stage")
    target.status = normalize_worker_status(target.status)
    target.objective = normalize_required_text(
        target.objective,
        field_name="codex_worker_tasks.objective",
    )
    target.worktree_path = normalize_optional_text(target.worktree_path)
    target.thread_id = normalize_optional_text(target.thread_id)
    target.last_summary = normalize_optional_text(target.last_summary)


def _normalize_gate(target: GateResult) -> None:
    target.id = normalize_required_text(target.id, field_name="gate_results.id")
    target.gate_name = normalize_required_text(target.gate_name, field_name="gate_results.gate_name")
    target.command = normalize_optional_text(target.command)
    target.log_path = normalize_optional_text(target.log_path)
    raw_status = getattr(target, "status", None)
    if raw_status is not None:
        target.status = normalize_gate_status(raw_status)
        target.passed = target.status == GateStatus.PASSED
    else:
        target.status = gate_status_for_passed(bool(target.passed))
    if target.exit_code is None and target.status in {GateStatus.PASSED, GateStatus.FAILED}:
        target.exit_code = 0 if target.status == GateStatus.PASSED else 1


def _normalize_artifact(target: Artifact) -> None:
    target.id = normalize_required_text(target.id, field_name="artifacts.id")
    target.kind = normalize_required_text(target.kind, field_name="artifacts.kind")
    target.path = normalize_required_text(target.path, field_name="artifacts.path")
    target.sha256 = normalize_required_text(target.sha256, field_name="artifacts.sha256").lower()
    existing_metadata = target.metadata_json if isinstance(target.metadata_json, dict) else {}
    target.metadata_json = build_artifact_metadata(
        kind=target.kind,
        path=target.path,
        sha256=target.sha256,
        metadata=existing_metadata,
    )


def _listen_for_persistence(model: type[Any], callback: Any) -> None:
    event.listen(model, "before_insert", callback)
    event.listen(model, "before_update", callback)


_listen_for_persistence(WorkflowRun, lambda *_args: _normalize_run(_args[2]))
_listen_for_persistence(WorkflowStep, lambda *_args: _normalize_step(_args[2]))
_listen_for_persistence(CodexCall, lambda *_args: _normalize_call(_args[2]))
_listen_for_persistence(CodexWorkerTask, lambda *_args: _normalize_worker_task(_args[2]))
_listen_for_persistence(GateResult, lambda *_args: _normalize_gate(_args[2]))
_listen_for_persistence(Artifact, lambda *_args: _normalize_artifact(_args[2]))
