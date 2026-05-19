#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

for name in chainlit worker api temporal; do
  pid_file=".runtime/${name}.pid"
  if [[ -f "$pid_file" ]]; then
    pid="$(cat "$pid_file")"
    if kill -0 "$pid" >/dev/null 2>&1; then
      kill "$pid" || true
    fi
    rm -f "$pid_file"
  fi
done

rm -f .runtime/chainlit.env

if command -v docker >/dev/null 2>&1; then
  sudo docker compose down >/dev/null 2>&1 || true
fi
echo "Local stack stopped"
