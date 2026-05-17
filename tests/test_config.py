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


def test_settings_accept_project_path_allowlist(tmp_path):
    settings = Settings(
        projects_root=tmp_path / "projects",
        worktrees_root=tmp_path / "worktrees",
        artifacts_root=tmp_path / "artifacts",
        project_path_allowlist=[tmp_path / "allowed", str(tmp_path / "more-allowed")],
    )

    assert settings.project_path_allowlist == [
        (tmp_path / "allowed").resolve(),
        (tmp_path / "more-allowed").resolve(),
    ]


def test_settings_parse_project_path_allowlist_from_plain_env_value(tmp_path, monkeypatch):
    monkeypatch.setenv("PROJECTS_ROOT", str(tmp_path / "projects"))
    monkeypatch.setenv("WORKTREES_ROOT", str(tmp_path / "worktrees"))
    monkeypatch.setenv("ARTIFACTS_ROOT", str(tmp_path / "artifacts"))
    monkeypatch.setenv("PROJECT_PATH_ALLOWLIST", str(tmp_path / "allowed"))

    settings = Settings(_env_file=None)

    assert settings.project_path_allowlist == [(tmp_path / "allowed").resolve()]
