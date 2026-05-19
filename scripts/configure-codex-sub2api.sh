#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

SERVER_DOC="${CODEX_SERVER_DOC:-${DEPLOY_SERVER_DOC:-/mnt/d/桌面/服务器.md}}"
CODEX_HOME_DIR="${CODEX_SUB2API_HOME:-$ROOT_DIR/.runtime/codex-sub2api}"
CODEX_ENV_FILE="${CODEX_ENV_FILE:-$ROOT_DIR/.runtime/codex.env}"
CODEX_MODEL_VALUE="${CODEX_MODEL:-gpt-5.4-fast}"
CODEX_SANDBOX_VALUE="${CODEX_SANDBOX:-workspace-write}"
CODEX_SERVICE_TIER_VALUE="${CODEX_SERVICE_TIER:-fast}"
CODEX_REASONING_EFFORT_VALUE="${CODEX_REASONING_EFFORT:-}"

if [[ ! -f "$SERVER_DOC" ]]; then
  echo "Codex Sub2API server doc not found: ${SERVER_DOC}" >&2
  exit 1
fi

extract_doc_value() {
  local pattern="$1"
  awk -v pattern="$pattern" '
    index($0, pattern) {
      sub(".*" pattern "[[:space:]]*[：:][[:space:]]*", "", $0)
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", $0)
      print
      exit
    }
  ' "$SERVER_DOC"
}

API_BASE_URL="${CODEX_API_BASE_URL:-$(extract_doc_value "OpenAI 兼容 API")}"
API_KEY="${CODEX_API_KEY:-$(extract_doc_value "一个api的密钥是")}"
if [[ -z "$API_KEY" ]]; then
  API_KEY="${CODEX_API_KEY:-$(extract_doc_value "Codex Remote API Key")}"
fi

if [[ -z "$API_BASE_URL" ]]; then
  echo "OpenAI compatible API URL was not found in ${SERVER_DOC}" >&2
  exit 1
fi

if [[ -z "$API_KEY" ]]; then
  echo "Sub2API key was not found in ${SERVER_DOC}" >&2
  exit 1
fi

toml_escape() {
  local value="$1"
  value="${value//\\/\\\\}"
  value="${value//\"/\\\"}"
  printf '%s' "$value"
}

mkdir -p "$CODEX_HOME_DIR" "$(dirname "$CODEX_ENV_FILE")"
chmod 700 "$CODEX_HOME_DIR"

{
  printf 'model = "%s"\n' "$(toml_escape "$CODEX_MODEL_VALUE")"
  printf 'model_provider = "sub2api"\n'
  printf 'service_tier = "%s"\n' "$(toml_escape "$CODEX_SERVICE_TIER_VALUE")"
  printf 'approval_policy = "never"\n'
  printf 'sandbox_mode = "%s"\n' "$(toml_escape "$CODEX_SANDBOX_VALUE")"
  printf 'disable_response_storage = true\n'
  if [[ -n "$CODEX_REASONING_EFFORT_VALUE" ]]; then
    printf 'model_reasoning_effort = "%s"\n' "$(toml_escape "$CODEX_REASONING_EFFORT_VALUE")"
  fi
  printf '\n[model_providers.sub2api]\n'
  printf 'name = "Sub2API"\n'
  printf 'wire_api = "responses"\n'
  printf 'base_url = "%s"\n' "$(toml_escape "$API_BASE_URL")"
  printf 'experimental_bearer_token = "%s"\n' "$(toml_escape "$API_KEY")"
} > "$CODEX_HOME_DIR/config.toml"
chmod 600 "$CODEX_HOME_DIR/config.toml"

{
  printf 'export CODEX_PROVIDER=%q\n' "sub2api"
  printf 'export CODEX_HOME=%q\n' "$CODEX_HOME_DIR"
  printf 'export CODEX_SUB2API_HOME=%q\n' "$CODEX_HOME_DIR"
  printf 'export CODEX_SERVER_DOC=%q\n' "$SERVER_DOC"
  printf 'export CODEX_API_BASE_URL=%q\n' "$API_BASE_URL"
  printf 'export CODEX_SERVICE_TIER=%q\n' "$CODEX_SERVICE_TIER_VALUE"
} > "$CODEX_ENV_FILE"

if [[ "${CODEX_SKIP_API_CHECK:-false}" != "true" ]]; then
  status="$(
    curl -sS -o /dev/null -w '%{http_code}' \
      -H "Authorization: Bearer ${API_KEY}" \
      "${API_BASE_URL%/}/models" || true
  )"
  if [[ "$status" != "200" ]]; then
    echo "Sub2API models check failed at ${API_BASE_URL%/}/models, http_status=${status}" >&2
    exit 1
  fi
fi

echo "Codex Sub2API config ready: CODEX_HOME=${CODEX_HOME_DIR}"
echo "Codex Sub2API base URL: ${API_BASE_URL}"
