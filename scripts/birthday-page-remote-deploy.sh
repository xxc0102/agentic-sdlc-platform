#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/deploy/birthday-page/.env}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing env file: $ENV_FILE" >&2
  echo "next step: cp $ROOT_DIR/deploy/birthday-page/.env.example $ENV_FILE" >&2
  exit 1
fi

for required_cmd in rsync ssh; do
  if ! command -v "$required_cmd" >/dev/null 2>&1; then
    echo "missing required command: $required_cmd" >&2
    exit 1
  fi
done

set -a
source "$ENV_FILE"
set +a

: "${BIRTHDAY_DEPLOY_HOST:?missing BIRTHDAY_DEPLOY_HOST in $ENV_FILE}"
: "${BIRTHDAY_DEPLOY_SSH_PORT:?missing BIRTHDAY_DEPLOY_SSH_PORT in $ENV_FILE}"
: "${BIRTHDAY_DEPLOY_SSH_USER:?missing BIRTHDAY_DEPLOY_SSH_USER in $ENV_FILE}"
: "${BIRTHDAY_REMOTE_DEPLOY_ROOT:?missing BIRTHDAY_REMOTE_DEPLOY_ROOT in $ENV_FILE}"

SSH_TARGET="${BIRTHDAY_DEPLOY_SSH_USER}@${BIRTHDAY_DEPLOY_HOST}"
SSH_ARGS=(-p "$BIRTHDAY_DEPLOY_SSH_PORT" -o StrictHostKeyChecking=accept-new)
RSYNC_SSH="ssh -p ${BIRTHDAY_DEPLOY_SSH_PORT} -o StrictHostKeyChecking=accept-new"
REMOTE_ROOT="$BIRTHDAY_REMOTE_DEPLOY_ROOT"

ssh "${SSH_ARGS[@]}" "$SSH_TARGET" \
  "mkdir -p \
    '$REMOTE_ROOT/projects/birthday-page' \
    '$REMOTE_ROOT/docker/birthday-page/entrypoint' \
    '$REMOTE_ROOT/nginx/birthday-page/templates' \
    '$REMOTE_ROOT/deploy/birthday-page' \
    '$REMOTE_ROOT/scripts'"

rsync -az -e "$RSYNC_SSH" --delete "${ROOT_DIR}/projects/birthday-page/" \
  "${SSH_TARGET}:${REMOTE_ROOT}/projects/birthday-page/"
rsync -az -e "$RSYNC_SSH" --delete "${ROOT_DIR}/docker/birthday-page/" \
  "${SSH_TARGET}:${REMOTE_ROOT}/docker/birthday-page/"
rsync -az -e "$RSYNC_SSH" --delete "${ROOT_DIR}/nginx/birthday-page/" \
  "${SSH_TARGET}:${REMOTE_ROOT}/nginx/birthday-page/"
rsync -az -e "$RSYNC_SSH" --delete --filter='protect .env' "${ROOT_DIR}/deploy/birthday-page/" \
  "${SSH_TARGET}:${REMOTE_ROOT}/deploy/birthday-page/"
rsync -az -e "$RSYNC_SSH" "${ROOT_DIR}/scripts/birthday-page-up.sh" \
  "${ROOT_DIR}/scripts/birthday-page-down.sh" \
  "${ROOT_DIR}/scripts/birthday-page-logs.sh" \
  "${ROOT_DIR}/scripts/birthday-page-healthcheck.sh" \
  "${SSH_TARGET}:${REMOTE_ROOT}/scripts/"

if [[ -f "$ENV_FILE" ]]; then
  rsync -az -e "$RSYNC_SSH" "$ENV_FILE" "${SSH_TARGET}:${REMOTE_ROOT}/deploy/birthday-page/.env"
fi

ssh "${SSH_ARGS[@]}" "$SSH_TARGET" "bash -lc '
  set -euo pipefail
  cd \"$REMOTE_ROOT\"
  if [[ ! -f deploy/birthday-page/.env ]]; then
    cp deploy/birthday-page/.env.example deploy/birthday-page/.env
  fi
  chmod 600 deploy/birthday-page/.env || true
  ENV_FILE=deploy/birthday-page/.env bash scripts/birthday-page-up.sh
  ENV_FILE=deploy/birthday-page/.env bash scripts/birthday-page-healthcheck.sh
'"

echo "remote deployment completed: http://${BIRTHDAY_DEPLOY_HOST}/"
