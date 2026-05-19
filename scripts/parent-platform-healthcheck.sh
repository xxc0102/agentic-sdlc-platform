#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/.env.parent-platform}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing env file: $ENV_FILE" >&2
  echo "next step: cp $ROOT_DIR/.env.parent-platform.example $ENV_FILE" >&2
  exit 1
fi

set -a
source "$ENV_FILE"
set +a

BASE_URL="${BASE_URL:-https://${SERVER_NAME}}"

curl -fsS "${BASE_URL}/health" >/dev/null
curl -fsS "${BASE_URL}/api/health" >/dev/null || true
curl -fsS -I "${BASE_URL}/" >/dev/null
curl -fsS "${BASE_URL}/api/admin/runtime-status/overview?current=1&size=1" >/dev/null || true
curl -fsS "${BASE_URL}/api/admin/runtime-status?current=1&size=1" >/dev/null || true

echo "healthcheck passed: ${BASE_URL}"
