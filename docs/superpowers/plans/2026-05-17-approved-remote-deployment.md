# Approved Remote Deployment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an approval-gated remote deployment stage that can deploy completed projects to the configured Hong Kong server.

**Architecture:** Deployment planning is a workflow activity that writes auditable artifacts. Real remote deployment is a deterministic Temporal activity gated by an explicit deploy approval signal. UI and Chainlit call API endpoints that signal the workflow.

**Tech Stack:** FastAPI, Temporal Python SDK, SQLAlchemy, Chainlit, vanilla JS console, pytest.

---

### Task 1: Configuration And Status Model

**Files:**
- Modify: `app/core/config.py`
- Modify: `app/db/schema.py`
- Modify: `app/workflows/run_state.py`
- Modify: `.env.example`
- Modify: `.runtime/runtime.env`
- Test: `tests/test_config.py`

- [ ] Add deploy settings to `Settings`.
- [ ] Add `deploy_waiting`, `deploy_approved`, and `deploy_rejected` run statuses.
- [ ] Set `CODEX_MODEL=gpt-5.4-fast` in runtime env files.
- [ ] Add tests that parse deploy settings and confirm defaults are safe.

### Task 2: API And Signals

**Files:**
- Modify: `app/api/approvals.py`
- Modify: `app/api/approvals_service.py`
- Modify: `app/workflows/sdlc_workflow.py`
- Test: `tests/test_api_runs.py`
- Test: `tests/test_sdlc_workflow.py`

- [ ] Add `approve_deploy` and `reject_deploy` workflow signals.
- [ ] Add API endpoints for deployment approval and rejection.
- [ ] Add workflow wait logic after deployment plan generation and before real deploy.
- [ ] Add tests for endpoint status updates and workflow source ordering.

### Task 3: Deployment Activities

**Files:**
- Create: `app/workflows/deployment.py`
- Modify: `app/workflows/activities.py`
- Modify: `app/workflows/worker.py`
- Modify: `app/workflows/step_catalog.py`
- Test: `tests/test_deployment.py`

- [ ] Build a deployment target object from settings without reading or leaking secrets.
- [ ] Generate `deployment-plan.md`.
- [ ] Implement `run_deploy_gate` so disabled deployment preserves no-op behavior, while enabled deployment writes command logs and gate results.
- [ ] Register new activities in the Temporal worker.
- [ ] Add tests for plan content and disabled deployment behavior.

### Task 4: Browser And Chainlit Controls

**Files:**
- Modify: `app/ui/index.html`
- Modify: `app/ui/app.js`
- Modify: `app/ui/chainlit_console_advisors.py`
- Modify: `app/ui/chainlit_console_commands.py`
- Modify: `app/ui/chainlit_console_presenters.py`
- Modify: `app/chainlit_app.py`
- Test: `tests/test_chainlit_console.py`

- [ ] Add "批准部署" and "拒绝部署" UI buttons.
- [ ] Enable the approve button only in `deploy_waiting`.
- [ ] Add Chainlit commands `批准部署` and `拒绝部署`.
- [ ] Prioritize deploy approval actions while the run waits for deployment approval.

### Task 5: Verification

**Files:**
- Modify: docs as needed

- [ ] Run targeted pytest for config, API, workflow, deployment, and Chainlit tests.
- [ ] Run `git diff --check`.
- [ ] Report exact verification output and remaining limitations.
