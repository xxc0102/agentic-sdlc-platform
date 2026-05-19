#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/deploy/birthday-page/.env}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing env file: $ENV_FILE" >&2
  echo "next step: cp $ROOT_DIR/deploy/birthday-page/.env.example $ENV_FILE" >&2
  exit 1
fi

set -a
source "$ENV_FILE"
set +a

PUBLIC_URL="${BIRTHDAY_BASE_URL%/}"
CHECK_URL="${BIRTHDAY_HEALTHCHECK_URL%/}"

curl -fsS "${CHECK_URL}/health" >/dev/null
curl -fsS -I "${CHECK_URL}/" >/dev/null

if [[ "$PUBLIC_URL" != "$CHECK_URL" ]]; then
  curl -fsS -I "${PUBLIC_URL}/" >/dev/null
fi

echo "healthcheck passed: ${PUBLIC_URL}/"
