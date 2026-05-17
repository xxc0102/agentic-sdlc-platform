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
export CODEX_SESSION_MODE="${CODEX_SESSION_MODE:-resume}"

bash scripts/dev-start.sh
# shellcheck disable=SC1091
source .runtime/runtime.env
bash scripts/run-worker.sh --background
if [[ "${START_CHAINLIT:-false}" == "true" ]]; then
  bash scripts/run-chainlit.sh --background
  # shellcheck disable=SC1091
  source .runtime/chainlit.env
fi

health_args=(--require-worker)
if [[ "${START_CHAINLIT:-false}" == "true" ]]; then
  health_args+=(--require-chainlit)
fi
bash scripts/check-stack.sh "${health_args[@]}"

echo "Agentic SDLC Platform started with real Codex mode."
echo "API health:   ${API_HEALTH_URL}"
echo "Console:      ${CONSOLE_URL}"
if [[ "${START_CHAINLIT:-false}" == "true" ]]; then
  echo "Chainlit:     ${CHAINLIT_URL}"
fi
echo "Temporal UI:  ${TEMPORAL_UI_URL}"
echo "CLIProxyAPI:  ${PROXY_URL}/management.html"
echo "CODEX_MODEL=${CODEX_MODEL}"
echo "CODEX_SANDBOX=${CODEX_SANDBOX}"
echo "CODEX_SESSION_MODE=${CODEX_SESSION_MODE}"
