from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Agentic SDLC Platform"
    database_url: str = "postgresql+psycopg://agentic_sdlc:agentic_sdlc@127.0.0.1:55432/agentic_sdlc"
    temporal_address: str = "127.0.0.1:7233"
    temporal_task_queue: str = "sdlc-task-queue"
    start_temporal_workflows: bool = True
    api_bearer_token: str = ""

    codex_mode: str = "exec"
    codex_provider: str = ""
    codex_api_base_url: str = ""
    codex_service_tier: str = "fast"
    codex_model: str = "gpt-5.4-fast"
    codex_sandbox: str = "workspace-write"
    codex_dry_run: bool = True
    codex_session_mode: str = "fresh"
    codex_worker_stale_seconds: int = 1800
    codex_exec_idle_timeout_seconds: int = 900

    projects_root: Path = Field(default=PROJECT_ROOT / "projects")
    worktrees_root: Path = Field(default=PROJECT_ROOT / "worktrees")
    artifacts_root: Path = Field(default=PROJECT_ROOT / "artifacts")
    project_path_allowlist: Annotated[list[Path], NoDecode] = Field(default_factory=list)
    feishu_webhook_url: str = ""
    gitea_base_url: str = ""
    gitea_token: str = ""
    gitea_owner: str = ""
    gitea_repo: str = ""
    gitea_base_branch: str = "main"
    deploy_enabled: bool = False
    deploy_require_approval: bool = True
    deploy_server_doc: Path = Path("/mnt/d/桌面/服务器.md")
    deploy_target_host: str = "185.197.30.147"
    deploy_target_port: int = 16525
    deploy_target_user: str = "root"
    deploy_ssh_key: Path | None = None
    deploy_base_path: str = "/opt/agentic-deployments"
    deploy_public_base_url: str = "http://185.197.30.147"
    deploy_public_port: int = 10000
    deploy_container_port: int = 8080
    deploy_health_path: str = "/health"
    deploy_timeout_seconds: int = 900

    @field_validator("projects_root", "worktrees_root", "artifacts_root", "deploy_server_doc", mode="before")
    @classmethod
    def validate_absolute_path(cls, value: str | Path) -> Path:
        path = Path(value).expanduser()
        if not path.is_absolute():
            raise ValueError(f"{path} must be an absolute path")
        return path

    @field_validator("deploy_ssh_key", mode="before")
    @classmethod
    def validate_optional_absolute_path(cls, value: str | Path | None) -> Path | None:
        if value in (None, ""):
            return None
        path = Path(value).expanduser()
        if not path.is_absolute():
            raise ValueError(f"{path} must be an absolute path")
        return path

    @field_validator("project_path_allowlist", mode="before")
    @classmethod
    def validate_project_path_allowlist(cls, value: object) -> list[Path]:
        if value in (None, "", []):
            return []
        raw_items: object = value
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                raw_items = json.loads(stripped)
            else:
                raw_items = [item.strip() for item in stripped.replace("\n", ",").split(",")]
        if not isinstance(raw_items, list):
            raw_items = [raw_items]

        allowlist: list[Path] = []
        for item in raw_items:
            if item in (None, ""):
                continue
            path = Path(item).expanduser()
            if not path.is_absolute():
                raise ValueError(f"{path} must be an absolute path")
            allowlist.append(path.resolve())
        return allowlist

    @field_validator("codex_session_mode")
    @classmethod
    def validate_codex_session_mode(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"fresh", "resume"}:
            raise ValueError("codex_session_mode must be fresh or resume")
        return normalized


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.projects_root.mkdir(parents=True, exist_ok=True)
    settings.worktrees_root.mkdir(parents=True, exist_ok=True)
    settings.artifacts_root.mkdir(parents=True, exist_ok=True)
    return settings


def reset_settings_cache() -> None:
    get_settings.cache_clear()
