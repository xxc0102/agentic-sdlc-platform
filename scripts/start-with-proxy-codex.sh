#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

export CODEX_DRY_RUN=false
export CODEX_MODE="${CODEX_MODE:-exec}"
export CODEX_MODEL="${CODEX_MODEL:-gpt-5.4-fast}"
export CODEX_SANDBOX="${CODEX_SANDBOX:-workspace-write}"
export CODEX_SESSION_MODE="${CODEX_SESSION_MODE:-resume}"
export CODEX_PROVIDER="${CODEX_PROVIDER:-sub2api}"
export CODEX_EXEC_IDLE_TIMEOUT_SECONDS="${CODEX_EXEC_IDLE_TIMEOUT_SECONDS:-900}"

persist_real_codex_runtime_env() {
  cat >> .runtime/runtime.env <<EOF
export CODEX_PROVIDER="${CODEX_PROVIDER}"
export CODEX_HOME="${CODEX_HOME:-}"
export CODEX_SUB2API_HOME="${CODEX_SUB2API_HOME:-}"
export CODEX_API_BASE_URL="${CODEX_API_BASE_URL:-}"
export CODEX_SERVICE_TIER="${CODEX_SERVICE_TIER:-fast}"
export CODEX_MODE="${CODEX_MODE}"
export CODEX_MODEL="${CODEX_MODEL}"
export CODEX_SANDBOX="${CODEX_SANDBOX}"
export CODEX_DRY_RUN="${CODEX_DRY_RUN}"
export CODEX_SESSION_MODE="${CODEX_SESSION_MODE}"
export CODEX_EXEC_IDLE_TIMEOUT_SECONDS="${CODEX_EXEC_IDLE_TIMEOUT_SECONDS}"
EOF
}

if [[ "$CODEX_PROVIDER" == "sub2api" ]]; then
  bash scripts/configure-codex-sub2api.sh
  # shellcheck disable=SC1091
  source .runtime/codex.env
else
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
fi

bash scripts/dev-start.sh
persist_real_codex_runtime_env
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
if [[ "$CODEX_PROVIDER" == "sub2api" ]]; then
  echo "Codex API:    ${CODEX_API_BASE_URL}"
else
  echo "CLIProxyAPI:  ${PROXY_URL}/management.html"
fi
echo "CODEX_PROVIDER=${CODEX_PROVIDER}"
echo "CODEX_MODEL=${CODEX_MODEL}"
echo "CODEX_SANDBOX=${CODEX_SANDBOX}"
echo "CODEX_SESSION_MODE=${CODEX_SESSION_MODE}"
echo "CODEX_EXEC_IDLE_TIMEOUT_SECONDS=${CODEX_EXEC_IDLE_TIMEOUT_SECONDS}"
