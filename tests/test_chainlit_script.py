from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_chainlit_script_exports_project_root_for_local_imports():
    script = (ROOT / "scripts" / "run-chainlit.sh").read_text(encoding="utf-8")

    assert 'export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"' in script


def test_chainlit_background_start_waits_until_http_ready():
    script = (ROOT / "scripts" / "run-chainlit.sh").read_text(encoding="utf-8")

    assert "--with asyncpg" in script
    assert "--headless" in script
    assert "setsid" in script
    assert "wait_for_chainlit" in script
    assert 'curl -fsS "http://127.0.0.1:${CHAINLIT_PORT:-8501}/auth/config"' in script
    assert "Chainlit did not become ready" in script


def test_chainlit_script_does_not_inherit_platform_database_url():
    script = (ROOT / "scripts" / "run-chainlit.sh").read_text(encoding="utf-8")

    assert 'export DATABASE_URL=""' in script
    assert 'export LITERAL_API_KEY=""' in script


def test_chainlit_script_enables_native_thread_history():
    script = (ROOT / "scripts" / "run-chainlit.sh").read_text(encoding="utf-8")
    config = (ROOT / ".chainlit" / "config.toml").read_text(encoding="utf-8")

    assert "--with aiosqlite" in script
    assert "CHAINLIT_AUTH_SECRET" in script
    assert "CHAINLIT_LOCAL_USERNAME" in script
    assert "CHAINLIT_LOCAL_PASSWORD" in script
    assert 'custom_js = "/public/agentic-history.js"' not in config
    assert 'custom_css = "/public/agentic-history.css"' not in config


def test_chainlit_script_reuses_runtime_api_base_and_persists_runtime_url():
    script = (ROOT / "scripts" / "run-chainlit.sh").read_text(encoding="utf-8")

    assert "source .runtime/runtime.env" in script
    assert 'export PLATFORM_API_BASE="${PLATFORM_API_BASE:-${API_BASE_URL:-http://127.0.0.1:8000}}"' in script
    assert "cat > .runtime/chainlit.env <<EOF" in script
    assert 'export CHAINLIT_URL="http://127.0.0.1:${CHAINLIT_PORT:-8501}"' in script


def test_chainlit_config_uses_chinese_and_translation_guard():
    config = (ROOT / ".chainlit" / "config.toml").read_text(encoding="utf-8")
    guard = (ROOT / "public" / "agentic-chainlit-guard.js").read_text(encoding="utf-8")

    assert 'language = "zh-CN"' in config
    assert 'custom_js = "/public/agentic-chainlit-guard.js"' in config
    assert 'content="notranslate"' in guard
    assert 'setAttribute("translate", "no")' in guard


def test_chainlit_technical_question_actions_have_distinct_names():
    source = (ROOT / "app" / "chainlit_app.py").read_text(encoding="utf-8")

    assert "technical_question_backend" in source
    assert "technical_question_database" in source
    assert "technical_question_workers" in source
    assert '"name": "technical_question"' not in source


def test_worker_background_start_allows_slow_temporal_connection():
    script = (ROOT / "scripts" / "run-worker.sh").read_text(encoding="utf-8")

    assert "for _ in {1..180}; do" in script
    assert "Worker did not become ready" in script


def test_dev_start_allows_slow_api_startup():
    script = (ROOT / "scripts" / "dev-start.sh").read_text(encoding="utf-8")

    assert "for _ in {1..120}; do" in script
    assert "API did not become ready" in script
