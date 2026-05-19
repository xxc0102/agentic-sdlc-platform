# Approved Remote Deployment Design

## Goal

Add a production-shaped deployment stage to Agentic SDLC so a completed run can deploy to the configured Hong Kong server only after explicit user approval.

## Server Target

- Server document: `/mnt/d/桌面/服务器.md`
- Target host: `185.197.30.147`
- SSH user: `root`
- SSH public port: `16525`
- Deployment base path: `/opt/agentic-deployments`
- Public base URL: `http://185.197.30.147`
- Preferred public port: `10000`
- Preferred container port: `8080`

Secrets from the server document must not be copied into artifacts, logs, repository files, UI text, or GitHub exports.

## Workflow

The workflow keeps the existing development gates, then adds a deployment approval boundary:

1. Codex workers implement the project.
2. Build, test, and review gates run.
3. `generate_deployment_plan` writes `deployment-plan.md`.
4. The run status becomes `deploy_waiting` when real deployment is enabled and approval is required.
5. The user approves or rejects deployment from the UI, Chainlit, or API.
6. If approved, `run_deploy_gate` executes the fixed remote deployment activity.
7. `verify_remote_deployment` records health check evidence.
8. The acceptance report includes deployment results.

When deployment is disabled, the platform keeps the old no-op behavior and records that no deployment was required.

## Responsibility Split

`deployment_codex_worker` style logic is represented by the deployment plan generation step. Codex can produce or update deployment files during normal worker execution, but it does not get unrestricted SSH control.

Temporal activities own the real deployment command execution. They build a fixed SSH command sequence from settings, write logs under `artifacts/<run_id>/logs`, and record gate evidence. This keeps deployment repeatable, auditable, and safer than letting a free-form Codex prompt run arbitrary server commands.

## Configuration

New settings:

- `DEPLOY_ENABLED`
- `DEPLOY_REQUIRE_APPROVAL`
- `DEPLOY_SERVER_DOC`
- `DEPLOY_TARGET_HOST`
- `DEPLOY_TARGET_PORT`
- `DEPLOY_TARGET_USER`
- `DEPLOY_BASE_PATH`
- `DEPLOY_PUBLIC_BASE_URL`
- `DEPLOY_PUBLIC_PORT`
- `DEPLOY_CONTAINER_PORT`
- `DEPLOY_HEALTH_PATH`
- `DEPLOY_TIMEOUT_SECONDS`

Defaults keep deployment disabled. Local development can generate deployment plans without connecting to the server.

## API And UI

New API endpoints:

- `POST /api/runs/{run_id}/approve-deploy`
- `POST /api/runs/{run_id}/reject-deploy`

The browser console and Chainlit console expose:

- Approve deployment
- Reject deployment
- Deployment logs through the existing log/report views

## Safety

- Deployment is disabled by default.
- Approval is required by default.
- Remote deployment logs are sanitized before being surfaced.
- The server document is referenced by path only.
- Remote commands are constrained to SSH, Docker Compose, directory setup, and health checks.
- Failed deployment records a failed gate and stops the workflow instead of marking the project completed.

## Acceptance Criteria

- New runs can enter `deploy_waiting` after review when `DEPLOY_ENABLED=true`.
- `approve-deploy` signals the workflow and changes status to `deploy_approved`.
- `reject-deploy` signals the workflow and changes status to `deploy_rejected`.
- The worker registers deployment plan and deployment activities.
- The UI and Chainlit can trigger deployment approval.
- Runtime config uses the requested Codex fast model for future `codex exec` calls.
- Tests cover config parsing, approval routing, workflow ordering, UI action ordering, and command parsing.
