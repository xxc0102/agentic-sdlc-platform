from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Agentic SDLC Platform"
    database_url: str = "postgresql+psycopg://agentic_sdlc:agentic_sdlc@127.0.0.1:55432/agentic_sdlc"
    temporal_address: str = "127.0.0.1:7233"
    temporal_task_queue: str = "sdlc-task-queue"
    start_temporal_workflows: bool = True

    codex_mode: str = "exec"
    codex_model: str = "gpt-5.4"
    codex_sandbox: str = "workspace-write"
    codex_dry_run: bool = True

    projects_root: Path = Field(default=PROJECT_ROOT / "projects")
    worktrees_root: Path = Field(default=PROJECT_ROOT / "worktrees")
    artifacts_root: Path = Field(default=PROJECT_ROOT / "artifacts")
    feishu_webhook_url: str = ""

    @field_validator("projects_root", "worktrees_root", "artifacts_root", mode="before")
    @classmethod
    def validate_absolute_path(cls, value: str | Path) -> Path:
        path = Path(value).expanduser()
        if not path.is_absolute():
            raise ValueError(f"{path} must be an absolute path")
        return path


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.projects_root.mkdir(parents=True, exist_ok=True)
    settings.worktrees_root.mkdir(parents=True, exist_ok=True)
    settings.artifacts_root.mkdir(parents=True, exist_ok=True)
    return settings


def reset_settings_cache() -> None:
    get_settings.cache_clear()

