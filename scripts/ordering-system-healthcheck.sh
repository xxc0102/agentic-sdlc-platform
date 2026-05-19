#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/deploy/ordering-system/.env}"
CURL_INSECURE="${CURL_INSECURE:-false}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing env file: $ENV_FILE" >&2
  echo "next step: cp $ROOT_DIR/deploy/ordering-system/.env.example $ENV_FILE" >&2
  exit 1
fi

set -a
source "$ENV_FILE"
set +a

BASE_URL="${ORDERING_BASE_URL:-http://127.0.0.1:8080}"
curl_args=(-fsS)
if [[ "${CURL_INSECURE}" == "true" ]]; then
  curl_args+=(-k)
fi

curl "${curl_args[@]}" "${BASE_URL}/health" >/dev/null
curl "${curl_args[@]}" "${BASE_URL}/api/health" >/dev/null
curl "${curl_args[@]}" -I "${BASE_URL}/" >/dev/null

echo "healthcheck passed: ${BASE_URL}"
