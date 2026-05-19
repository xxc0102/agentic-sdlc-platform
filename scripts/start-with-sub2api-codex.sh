#!/usr/bin/env bash
set -euo pipefail

export CODEX_PROVIDER=sub2api
exec "$(dirname "${BASH_SOURCE[0]}")/start-with-proxy-codex.sh" "$@"
