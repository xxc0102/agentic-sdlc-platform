from __future__ import annotations

from app.core.config import Settings


def test_settings_accept_absolute_roots(tmp_path):
    settings = Settings(
        projects_root=tmp_path / "projects",
        worktrees_root=tmp_path / "worktrees",
        artifacts_root=tmp_path / "artifacts",
    )

    assert settings.projects_root.is_absolute()
    assert settings.worktrees_root.is_absolute()
    assert settings.artifacts_root.is_absolute()

