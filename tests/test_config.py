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


def test_deploy_settings_default_to_safe_approval_gated_mode(tmp_path):
    settings = Settings(
        projects_root=tmp_path / "projects",
        worktrees_root=tmp_path / "worktrees",
        artifacts_root=tmp_path / "artifacts",
    )

    assert settings.deploy_enabled is False
    assert settings.deploy_require_approval is True
    assert settings.deploy_target_host == "185.197.30.147"
    assert settings.deploy_target_port == 16525
    assert settings.deploy_target_user == "root"
    assert settings.deploy_base_path == "/opt/agentic-deployments"
    assert settings.deploy_public_port == 10000
    assert settings.deploy_container_port == 8080


def test_codex_provider_settings_are_available_for_runtime_display(tmp_path):
    settings = Settings(
        projects_root=tmp_path / "projects",
        worktrees_root=tmp_path / "worktrees",
        artifacts_root=tmp_path / "artifacts",
        codex_provider="sub2api",
        codex_api_base_url="http://38.76.205.41:8080/v1",
        codex_service_tier="fast",
    )

    assert settings.codex_provider == "sub2api"
    assert settings.codex_api_base_url == "http://38.76.205.41:8080/v1"
    assert settings.codex_service_tier == "fast"
