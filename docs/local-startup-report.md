# Local Startup Report

Date: 2026-05-09

## Result

The platform was started and verified locally.

Verified endpoints:

- API: http://127.0.0.1:8000/api/health
- Temporal gRPC: 127.0.0.1:7233
- Temporal UI: http://127.0.0.1:8233

Verified smoke run:

- Run ID: `b8ff13d3-b132-427c-a88a-5d02d54a1d19`
- Artifacts generated under `artifacts/b8ff13d3-b132-427c-a88a-5d02d54a1d19/`
- Required files generated: `spec.md`, `plan.md`, `acceptance-report.md`

## Commands Verified

```bash
uv run pytest -v
uv run ruff check .
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/smoke-test.sh
```

## Local Mode

The default startup mode is currently:

```bash
AGENTIC_STACK_MODE=local
```

This uses:

- Temporal CLI dev server with local SQLite persistence
- FastAPI on port `8000`
- Control-plane database at `.runtime/agentic_sdlc.db`

Docker Compose remains available:

```bash
AGENTIC_STACK_MODE=docker bash scripts/dev-start.sh
```

## Docker Note

Docker itself was fixed and verified with `hello-world`. Docker Hub image pulls for larger images were unstable in this network environment, failing with TLS timeout / unexpected EOF while pulling registry blobs. Docker daemon proxy and single-download settings were applied to improve reliability:

- `/etc/systemd/system/docker.service.d/proxy.conf`
- `/etc/docker/daemon.json` with `max-concurrent-downloads: 1`

## System Package Note

The unrelated MySQL half-configured package state was cleared with `dpkg --configure -a` while preventing package scripts from starting MySQL. `apt-get check` now exits successfully. MySQL service startup itself was not changed; it still needs separate attention if MySQL is required on this machine.

