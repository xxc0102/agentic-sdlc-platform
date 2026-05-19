from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DeploymentTarget:
    host: str
    port: int
    user: str
    base_path: str
    public_base_url: str
    public_port: int
    container_port: int
    health_path: str
    server_doc: Path
    ssh_key: Path | None = None

    @property
    def remote(self) -> str:
        return f"{self.user}@{self.host}"

    @property
    def public_url(self) -> str:
        base = self.public_base_url.rstrip("/")
        path = self.health_path if self.health_path.startswith("/") else f"/{self.health_path}"
        if self.public_port in {80, 443}:
            return f"{base}{path}"
        return f"{base}:{self.public_port}{path}"


def deployment_target_from_settings(settings: Any) -> DeploymentTarget:
    return DeploymentTarget(
        host=str(settings.deploy_target_host),
        port=int(settings.deploy_target_port),
        user=str(settings.deploy_target_user),
        base_path=str(settings.deploy_base_path).rstrip("/"),
        public_base_url=str(settings.deploy_public_base_url),
        public_port=int(settings.deploy_public_port),
        container_port=int(settings.deploy_container_port),
        health_path=str(settings.deploy_health_path or "/"),
        server_doc=Path(settings.deploy_server_doc),
        ssh_key=Path(settings.deploy_ssh_key) if settings.deploy_ssh_key else None,
    )


def deployment_slug(requirement: str, run_id: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", requirement.strip().lower()).strip("-")
    if not cleaned:
        cleaned = "agentic-project"
    return f"{cleaned[:36]}-{run_id[:8]}"


def remote_deployment_path(target: DeploymentTarget, requirement: str, run_id: str) -> str:
    return f"{target.base_path}/{deployment_slug(requirement, run_id)}"


def build_deployment_plan_markdown(
    *,
    run_id: str,
    requirement: str,
    target: DeploymentTarget,
    worktree_path: Path,
    changed_files: list[str],
) -> str:
    changed_text = "\n".join(f"- `{path}`" for path in changed_files) if changed_files else "- 暂无记录"
    remote_path = remote_deployment_path(target, requirement, run_id)
    return "\n".join(
        [
            "# Deployment Plan",
            "",
            f"- Run ID: `{run_id}`",
            f"- Target: `{target.remote}`",
            f"- SSH port: `{target.port}`",
            f"- Server document: `{target.server_doc}`",
            f"- Remote path: `{remote_path}`",
            f"- Worktree: `{worktree_path}`",
            f"- Public health URL: `{target.public_url}`",
            "",
            "## Changed Files",
            "",
            changed_text,
            "",
            "## Fixed Deployment Commands",
            "",
            "```bash",
            f"ssh -p {target.port} {target.remote} 'mkdir -p {remote_path}'",
            f"rsync -az --delete --exclude .git --exclude .venv <worktree>/ {target.remote}:{remote_path}/",
            f"ssh -p {target.port} {target.remote} 'cd {remote_path} && docker compose up -d --build && docker compose ps'",
            f"curl -fsS {target.public_url}",
            "```",
            "",
            "## Approval Rule",
            "",
            "真实部署前必须由用户批准。敏感凭据不会写入此计划。",
            "",
        ]
    )


def remote_deploy_commands(
    *,
    target: DeploymentTarget,
    requirement: str,
    run_id: str,
    worktree_path: Path,
) -> list[list[str]]:
    remote_path = remote_deployment_path(target, requirement, run_id)
    source = f"{worktree_path.resolve()}/"
    ssh_options = [
        "-p",
        str(target.port),
        "-o",
        "BatchMode=yes",
        "-o",
        "StrictHostKeyChecking=accept-new",
    ]
    if target.ssh_key is not None:
        ssh_options.extend(["-i", str(target.ssh_key)])
    rsync_ssh = " ".join(["ssh", *ssh_options])
    return [
        ["ssh", *ssh_options, target.remote, f"mkdir -p {remote_path}"],
        [
            "rsync",
            "-az",
            "--delete",
            "--exclude",
            ".git",
            "--exclude",
            ".venv",
            "-e",
            rsync_ssh,
            source,
            f"{target.remote}:{remote_path}/",
        ],
        [
            "ssh",
            *ssh_options,
            target.remote,
            f"cd {remote_path} && docker compose up -d --build && docker compose ps",
        ],
        ["curl", "-fsS", target.public_url],
    ]
