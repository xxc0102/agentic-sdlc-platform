#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

export START_CHAINLIT=true

bash scripts/start-with-sub2api-codex.sh

cat <<'EOF'

===== Agentic SDLC started =====
Console:     http://127.0.0.1:8000/console
Chainlit:    http://127.0.0.1:8501
Temporal UI: http://127.0.0.1:8233

Keep this window open while using the platform.
EOF

exec bash -i
