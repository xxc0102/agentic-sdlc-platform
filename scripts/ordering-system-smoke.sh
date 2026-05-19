#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/deploy/ordering-system/.env}"
CURL_INSECURE="${CURL_INSECURE:-false}"
SMOKE_USERNAME="${SMOKE_USERNAME:-coffee.admin}"
SMOKE_PASSWORD="${SMOKE_PASSWORD:-123456}"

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

bash "$ROOT_DIR/scripts/ordering-system-healthcheck.sh"

response="$(
  curl "${curl_args[@]}" \
    -H 'Content-Type: application/json' \
    -X POST \
    "${BASE_URL}/api/auth/login" \
    -d "{\"userName\":\"${SMOKE_USERNAME}\",\"password\":\"${SMOKE_PASSWORD}\"}"
)"

if ! grep -q '"token"' <<<"$response"; then
  echo "smoke login failed: /api/auth/login did not return token" >&2
  exit 1
fi

coffee_response="$(
  curl "${curl_args[@]}" \
    -H 'Content-Type: application/json' \
    -X POST \
    "${BASE_URL}/coffee/auth/login" \
    -d "{\"username\":\"${SMOKE_USERNAME}\",\"password\":\"${SMOKE_PASSWORD}\"}"
)"

if ! grep -q '"store"' <<<"$coffee_response"; then
  echo "smoke login failed: /coffee/auth/login did not return store payload" >&2
  exit 1
fi

echo "smoke passed: admin and coffee logins are reachable"
