from __future__ import annotations

import os
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_configure_codex_sub2api_reads_server_doc_without_printing_key(tmp_path):
    server_doc = tmp_path / "服务器.md"
    server_doc.write_text(
        "\n".join(
            [
                "OpenAI 兼容 API：http://127.0.0.1:18080/v1",
                "一个api的密钥是：test-secret-placeholder-123456",
            ]
        ),
        encoding="utf-8",
    )
    codex_home = tmp_path / "codex-home"
    codex_env = tmp_path / "codex.env"

    env = os.environ.copy()
    env.update(
        {
            "CODEX_SERVER_DOC": str(server_doc),
            "CODEX_SUB2API_HOME": str(codex_home),
            "CODEX_ENV_FILE": str(codex_env),
            "CODEX_SKIP_API_CHECK": "true",
            "CODEX_API_BASE_URL": "",
            "CODEX_API_KEY": "",
            "CODEX_MODEL": "gpt-5.4-fast",
            "CODEX_SANDBOX": "workspace-write",
        }
    )

    result = subprocess.run(
        ["bash", "scripts/configure-codex-sub2api.sh"],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )

    assert "test-secret-placeholder-123456" not in result.stdout
    assert "test-secret-placeholder-123456" not in result.stderr
    config = (codex_home / "config.toml").read_text(encoding="utf-8")
    assert 'model = "gpt-5.4-fast"' in config
    assert 'model_provider = "sub2api"' in config
    assert 'service_tier = "fast"' in config
    assert 'base_url = "http://127.0.0.1:18080/v1"' in config
    assert 'experimental_bearer_token = "test-secret-placeholder-123456"' in config

    env_file = codex_env.read_text(encoding="utf-8")
    assert "CODEX_HOME=" in env_file
    assert "CODEX_PROVIDER=sub2api" in env_file
    assert "test-secret-placeholder-123456" not in env_file
