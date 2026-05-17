from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeployResult:
    passed: bool
    start_command: str | None = None
    stop_command: str | None = None
    health_url: str | None = None
    log_path: str | None = None


def no_deploy_required() -> DeployResult:
    return DeployResult(passed=True)

