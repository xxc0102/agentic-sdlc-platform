from __future__ import annotations

from pathlib import Path

from app.core.config import Settings, get_settings


def resolve_project_path(project_path: str | Path | None) -> Path | None:
    if project_path is None:
        return None
    return Path(project_path).expanduser().resolve()


def ensure_project_path_allowed(
    project_path: str | Path | None,
    settings: Settings | None = None,
) -> Path | None:
    candidate = resolve_project_path(project_path)
    if candidate is None:
        return None
    active_settings = settings or get_settings()
    allowlist = list(active_settings.project_path_allowlist)
    if not allowlist:
        return candidate
    for allowed_root in allowlist:
        try:
            candidate.relative_to(allowed_root)
            return candidate
        except ValueError:
            continue
    allowed_text = ", ".join(str(path) for path in allowlist)
    raise ValueError(f"project_path must stay within configured allowlist: {allowed_text}")
