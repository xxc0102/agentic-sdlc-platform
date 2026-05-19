from __future__ import annotations

from pathlib import Path

from app.workflows.deployment import (
    DeploymentTarget,
    build_deployment_plan_markdown,
    remote_deploy_commands,
)


def test_deployment_plan_references_target_without_leaking_secret_markers(tmp_path):
    target = DeploymentTarget(
        host="185.197.30.147",
        port=16525,
        user="root",
        base_path="/opt/agentic-deployments",
        public_base_url="http://185.197.30.147",
        public_port=10000,
        container_port=8080,
        health_path="/health",
        server_doc=Path("/mnt/d/桌面/服务器.md"),
        ssh_key=Path("/home/xxc/.ssh/hk_server"),
    )

    markdown = build_deployment_plan_markdown(
        run_id="run-123",
        requirement="部署点餐系统",
        target=target,
        worktree_path=tmp_path / "worktree",
        changed_files=["docker-compose.yml", "README.md"],
    )

    assert "185.197.30.147" in markdown
    assert "16525" in markdown
    assert "/mnt/d/桌面/服务器.md" in markdown
    assert "docker compose up -d --build" in markdown
    assert "password" not in markdown.lower()
    assert "密码" not in markdown


def test_remote_deploy_commands_use_batch_mode_and_optional_ssh_key(tmp_path):
    target = DeploymentTarget(
        host="185.197.30.147",
        port=16525,
        user="root",
        base_path="/opt/agentic-deployments",
        public_base_url="http://185.197.30.147",
        public_port=10000,
        container_port=8080,
        health_path="/health",
        server_doc=Path("/mnt/d/桌面/服务器.md"),
        ssh_key=Path("/home/xxc/.ssh/hk_server"),
    )

    commands = remote_deploy_commands(
        target=target,
        requirement="部署点餐系统",
        run_id="run-123",
        worktree_path=tmp_path,
    )

    assert commands[0][:3] == ["ssh", "-p", "16525"]
    assert "-o" in commands[0]
    assert "BatchMode=yes" in commands[0]
    assert "-i" in commands[0]
    assert "/home/xxc/.ssh/hk_server" in commands[0]
    rsync_command = commands[1]
    assert "-e" in rsync_command
    assert "BatchMode=yes" in rsync_command[rsync_command.index("-e") + 1]
