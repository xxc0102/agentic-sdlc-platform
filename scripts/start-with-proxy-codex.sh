#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PROXY_URL="${CLI_PROXY_URL:-http://127.0.0.1:8417}"
PROXY_BAT='D:\桌面\CLIProxyAPI-main\start-cli-proxy-api-main.bat'

proxy_ready() {
  curl -fsS "${PROXY_URL}/management.html" >/dev/null 2>&1
}

if ! proxy_ready; then
  if command -v cmd.exe >/dev/null 2>&1; then
    cmd.exe /c "$PROXY_BAT" >/dev/null 2>&1 || true
    sleep 3
  fi
fi

if ! proxy_ready; then
  echo "CLIProxyAPI is not reachable at ${PROXY_URL}" >&2
  echo "Start it first: D:\\桌面\\CLIProxyAPI-main\\start-cli-proxy-api-main.bat" >&2
  exit 1
fi

export CODEX_DRY_RUN=false
export CODEX_MODE="${CODEX_MODE:-exec}"
export CODEX_MODEL="${CODEX_MODEL:-gpt-5.4}"
export CODEX_SANDBOX="${CODEX_SANDBOX:-workspace-write}"

bash scripts/dev-start.sh
bash scripts/run-worker.sh --background

echo "Agentic SDLC Platform started with real Codex mode."
echo "API:          http://127.0.0.1:8000/api/health"
echo "Temporal UI: http://127.0.0.1:8233"
echo "CLIProxyAPI: ${PROXY_URL}/management.html"
echo "CODEX_MODEL=${CODEX_MODEL}"
echo "CODEX_SANDBOX=${CODEX_SANDBOX}"
