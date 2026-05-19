from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_dev_start_persists_runtime_urls_and_healthcheck_hint():
    script = read("scripts/dev-start.sh")

    assert 'export AGENTIC_STACK_MODE="$STACK_MODE"' in script
    assert 'export API_BASE_URL="$API_BASE_URL"' in script
    assert 'export API_HEALTH_URL="$API_HEALTH_URL"' in script
    assert 'export CONSOLE_URL="$CONSOLE_URL"' in script
    assert 'bash scripts/check-stack.sh' in script


def test_check_stack_script_checks_api_temporal_worker_and_chainlit_logs():
    script = read("scripts/check-stack.sh")

    assert "API_HEALTH_URL" in script
    assert "TEMPORAL_UI_URL" in script
    assert "/auth/config" in script
    assert "artifacts/dev-api.log" in script
    assert "artifacts/dev-worker.log" in script
    assert ".runtime/chainlit.log" in script


def test_proxy_start_uses_runtime_urls_in_summary():
    script = read("scripts/start-with-proxy-codex.sh")

    assert "source .runtime/runtime.env" in script
    assert 'echo "API health:   ${API_HEALTH_URL}"' in script
    assert 'echo "Console:      ${CONSOLE_URL}"' in script
    assert 'echo "Temporal UI:  ${TEMPORAL_UI_URL}"' in script


def test_docker_compose_binds_ports_to_loopback():
    compose = read("docker-compose.yml")

    assert '- "127.0.0.1:55432:5432"' in compose
    assert '- "127.0.0.1:7233:7233"' in compose
    assert '- "127.0.0.1:8088:8080"' in compose


def test_readme_covers_dev_demo_and_troubleshooting_paths():
    readme = read("README.md")

    assert "标准开发路径" in readme
    assert "演示路径" in readme
    assert "一键启动-Agentic-SDLC.cmd" in readme
    assert "一键停止-Agentic-SDLC.cmd" in readme
    assert "日志与排障入口" in readme
    assert "bash scripts/check-stack.sh" in readme
    assert "START_CHAINLIT=true bash scripts/start-with-sub2api-codex.sh" in readme
    assert "START_CHAINLIT=true bash scripts/start-with-proxy-codex.sh" in readme


def test_chainlit_guide_covers_login_health_and_log_entrypoints():
    guide = read("chainlit.md")

    assert "bash scripts/run-chainlit.sh --background" in guide
    assert "CHAINLIT_LOCAL_USERNAME" in guide
    assert "CHAINLIT_LOCAL_PASSWORD" in guide
    assert "bash scripts/check-stack.sh" in guide
    assert ".runtime/chainlit.log" in guide


def test_operations_runbook_covers_stack_modes_ports_and_logs():
    operations = read("docs/operations.md")

    assert "AGENTIC_STACK_MODE=local" in operations
    assert "AGENTIC_STACK_MODE=docker bash scripts/dev-start.sh" in operations
    assert "127.0.0.1:8000" in operations
    assert "127.0.0.1:7233" in operations
    assert "127.0.0.1:8233" in operations
    assert "127.0.0.1:8088" in operations
    assert "artifacts/dev-api.log" in operations
    assert "artifacts/dev-temporal.log" in operations
    assert "artifacts/dev-worker.log" in operations
