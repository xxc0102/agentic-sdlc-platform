from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Any

from sqlalchemy import Enum


def _enum_values(enum_cls: type[StrEnum]) -> list[str]:
    return [member.value for member in enum_cls]


def enum_column(enum_cls: type[StrEnum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        values_callable=_enum_values,
    )


class RunStatus(StrEnum):
    INTAKE = "intake"
    TECHNICAL_REVIEW = "technical_review"
    TECHNICAL_APPROVED = "technical_approved"
    TECHNICAL_REJECTED = "technical_rejected"
    SPEC_WAITING = "spec_waiting"
    SPEC_REJECTED = "spec_rejected"
    APPROVED = "approved"
    PLANNING = "planning"
    WORKER_PLANNING = "worker_planning"
    WORKER_EXECUTING = "worker_executing"
    IMPLEMENTING = "implementing"
    BUILDING = "building"
    TESTING = "testing"
    REVIEWING = "reviewing"
    DEPLOY_WAITING = "deploy_waiting"
    DEPLOY_APPROVED = "deploy_approved"
    DEPLOY_REJECTED = "deploy_rejected"
    DEPLOYING = "deploying"
    REPORTING = "reporting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TEMPORAL_START_FAILED = "temporal_start_failed"


class StepStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class WorkerStatus(StrEnum):
    PLANNED = "planned"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ApprovalStatus(StrEnum):
    NOT_REQUESTED = "not_requested"
    TECHNICAL_PENDING = "technical_pending"
    TECHNICAL_APPROVED = "technical_approved"
    TECHNICAL_REJECTED = "technical_rejected"
    SPEC_PENDING = "spec_pending"
    SPEC_APPROVED = "spec_approved"
    SPEC_REJECTED = "spec_rejected"
    DEPLOY_PENDING = "deploy_pending"
    DEPLOY_APPROVED = "deploy_approved"
    DEPLOY_REJECTED = "deploy_rejected"
    CANCELLED = "cancelled"


class GateStatus(StrEnum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


RUN_STATUS_ENUM = enum_column(RunStatus, "run_status")
STEP_STATUS_ENUM = enum_column(StepStatus, "step_status")
WORKER_STATUS_ENUM = enum_column(WorkerStatus, "worker_status")
APPROVAL_STATUS_ENUM = enum_column(ApprovalStatus, "approval_status")
GATE_STATUS_ENUM = enum_column(GateStatus, "gate_status")


APPROVAL_STATUS_BY_RUN_STATUS: dict[RunStatus, ApprovalStatus] = {
    RunStatus.INTAKE: ApprovalStatus.NOT_REQUESTED,
    RunStatus.TECHNICAL_REVIEW: ApprovalStatus.TECHNICAL_PENDING,
    RunStatus.TECHNICAL_APPROVED: ApprovalStatus.TECHNICAL_APPROVED,
    RunStatus.TECHNICAL_REJECTED: ApprovalStatus.TECHNICAL_REJECTED,
    RunStatus.SPEC_WAITING: ApprovalStatus.SPEC_PENDING,
    RunStatus.SPEC_REJECTED: ApprovalStatus.SPEC_REJECTED,
    RunStatus.APPROVED: ApprovalStatus.SPEC_APPROVED,
    RunStatus.PLANNING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.WORKER_PLANNING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.WORKER_EXECUTING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.IMPLEMENTING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.BUILDING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.TESTING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.REVIEWING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.DEPLOY_WAITING: ApprovalStatus.DEPLOY_PENDING,
    RunStatus.DEPLOY_APPROVED: ApprovalStatus.DEPLOY_APPROVED,
    RunStatus.DEPLOY_REJECTED: ApprovalStatus.DEPLOY_REJECTED,
    RunStatus.DEPLOYING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.REPORTING: ApprovalStatus.SPEC_APPROVED,
    RunStatus.COMPLETED: ApprovalStatus.SPEC_APPROVED,
    RunStatus.FAILED: ApprovalStatus.SPEC_APPROVED,
    RunStatus.CANCELLED: ApprovalStatus.CANCELLED,
    RunStatus.TEMPORAL_START_FAILED: ApprovalStatus.NOT_REQUESTED,
}


def normalize_required_text(value: str, *, field_name: str) -> str:
    normalized = str(value).strip()
    if not normalized:
        raise ValueError(f"{field_name} cannot be blank")
    return normalized


def normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    return normalized or None


def normalize_run_status(value: RunStatus | str) -> RunStatus:
    return RunStatus(str(value).strip().lower())


def normalize_step_status(value: StepStatus | str) -> StepStatus:
    return StepStatus(str(value).strip().lower())


def normalize_worker_status(value: WorkerStatus | str) -> WorkerStatus:
    return WorkerStatus(str(value).strip().lower())


def normalize_approval_status(value: ApprovalStatus | str) -> ApprovalStatus:
    return ApprovalStatus(str(value).strip().lower())


def normalize_gate_status(value: GateStatus | str) -> GateStatus:
    return GateStatus(str(value).strip().lower())


def approval_status_for_run_status(
    value: RunStatus | str,
    *,
    current: ApprovalStatus | str | None = None,
) -> ApprovalStatus:
    normalized_status = normalize_run_status(value)
    if normalized_status in {RunStatus.FAILED, RunStatus.CANCELLED} and current is not None:
        preserved = normalize_approval_status(current)
        if preserved != ApprovalStatus.NOT_REQUESTED:
            return preserved
    return APPROVAL_STATUS_BY_RUN_STATUS[normalized_status]


def gate_status_for_passed(passed: bool) -> GateStatus:
    return GateStatus.PASSED if passed else GateStatus.FAILED


def build_artifact_metadata(
    *,
    kind: str,
    path: str,
    sha256: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized_path = Path(path)
    artifact_metadata = dict(metadata or {})
    artifact_metadata.update(
        {
            "kind": normalize_required_text(kind, field_name="artifacts.kind"),
            "filename": normalized_path.name,
            "suffix": normalized_path.suffix,
            "bytes": normalized_path.stat().st_size if normalized_path.exists() else None,
            "exists": normalized_path.exists(),
            "sha256": normalize_required_text(sha256, field_name="artifacts.sha256").lower(),
        }
    )
    return artifact_metadata
