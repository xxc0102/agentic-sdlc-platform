-- PostgreSQL main-database migration for status model unification.
-- Chainlit history stays on its dedicated SQLite file initialized by app/chainlit_persistence.py.

ALTER TABLE workflow_runs
    ADD COLUMN IF NOT EXISTS approval_status VARCHAR(32) NOT NULL DEFAULT 'not_requested';

UPDATE workflow_runs
SET approval_status = CASE status
    WHEN 'technical_review' THEN 'technical_pending'
    WHEN 'technical_approved' THEN 'technical_approved'
    WHEN 'technical_rejected' THEN 'technical_rejected'
    WHEN 'spec_waiting' THEN 'spec_pending'
    WHEN 'spec_rejected' THEN 'spec_rejected'
    WHEN 'approved' THEN 'spec_approved'
    WHEN 'planning' THEN 'spec_approved'
    WHEN 'worker_planning' THEN 'spec_approved'
    WHEN 'worker_executing' THEN 'spec_approved'
    WHEN 'implementing' THEN 'spec_approved'
    WHEN 'building' THEN 'spec_approved'
    WHEN 'testing' THEN 'spec_approved'
    WHEN 'reviewing' THEN 'spec_approved'
    WHEN 'deploying' THEN 'spec_approved'
    WHEN 'reporting' THEN 'spec_approved'
    WHEN 'completed' THEN 'spec_approved'
    WHEN 'failed' THEN CASE
        WHEN worktree_path IS NOT NULL
            OR EXISTS (
                SELECT 1 FROM codex_worker_tasks task WHERE task.run_id = workflow_runs.id
            )
            OR EXISTS (
                SELECT 1 FROM gate_results gate WHERE gate.run_id = workflow_runs.id
            )
            OR EXISTS (
                SELECT 1
                FROM artifacts artifact
                WHERE artifact.run_id = workflow_runs.id
                  AND artifact.kind IN ('plan', 'worker_plan', 'worker_plan_markdown', 'pr_review', 'report')
            )
        THEN 'spec_approved'
        WHEN EXISTS (
            SELECT 1 FROM artifacts artifact
            WHERE artifact.run_id = workflow_runs.id AND artifact.kind = 'spec'
        ) THEN 'spec_pending'
        WHEN EXISTS (
            SELECT 1 FROM artifacts artifact
            WHERE artifact.run_id = workflow_runs.id AND artifact.kind = 'technical_decisions'
        ) THEN 'technical_pending'
        ELSE 'not_requested'
    END
    WHEN 'cancelled' THEN CASE
        WHEN worktree_path IS NOT NULL
            OR EXISTS (
                SELECT 1 FROM codex_worker_tasks task WHERE task.run_id = workflow_runs.id
            )
            OR EXISTS (
                SELECT 1
                FROM artifacts artifact
                WHERE artifact.run_id = workflow_runs.id
                  AND artifact.kind IN ('plan', 'worker_plan', 'worker_plan_markdown', 'pr_review', 'report')
            )
        THEN 'spec_approved'
        WHEN EXISTS (
            SELECT 1 FROM artifacts artifact
            WHERE artifact.run_id = workflow_runs.id AND artifact.kind = 'spec'
        ) THEN 'spec_pending'
        WHEN EXISTS (
            SELECT 1 FROM artifacts artifact
            WHERE artifact.run_id = workflow_runs.id AND artifact.kind = 'technical_decisions'
        ) THEN 'technical_pending'
        ELSE 'not_requested'
    END
    ELSE 'not_requested'
END;

ALTER TABLE gate_results
    ADD COLUMN IF NOT EXISTS status VARCHAR(16) NOT NULL DEFAULT 'pending';

UPDATE gate_results
SET status = CASE
    WHEN passed IS TRUE THEN 'passed'
    WHEN passed IS FALSE THEN 'failed'
    ELSE 'pending'
END;

ALTER TABLE artifacts
    ADD COLUMN IF NOT EXISTS metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb;

UPDATE artifacts
SET metadata_json = COALESCE(metadata_json, '{}'::jsonb) || jsonb_build_object(
    'kind', kind,
    'filename', regexp_replace(path, '^.*/', ''),
    'suffix', COALESCE(substring(regexp_replace(path, '^.*/', '') from '\.[^.]+$'), ''),
    'sha256', lower(sha256)
)
WHERE metadata_json IS NULL OR metadata_json = '{}'::jsonb;

CREATE INDEX IF NOT EXISTS ix_workflow_runs_status_created_at
    ON workflow_runs (status, created_at);
CREATE INDEX IF NOT EXISTS ix_workflow_runs_approval_status_updated_at
    ON workflow_runs (approval_status, updated_at);
CREATE INDEX IF NOT EXISTS ix_workflow_steps_run_name_started_at
    ON workflow_steps (run_id, name, started_at);
CREATE INDEX IF NOT EXISTS ix_codex_calls_run_created_at
    ON codex_calls (run_id, created_at);
CREATE INDEX IF NOT EXISTS ix_codex_calls_thread_id_created_at
    ON codex_calls (thread_id, created_at);
CREATE INDEX IF NOT EXISTS ix_codex_worker_tasks_run_sequence
    ON codex_worker_tasks (run_id, sequence);
CREATE INDEX IF NOT EXISTS ix_codex_worker_tasks_status_updated_at
    ON codex_worker_tasks (status, updated_at);
CREATE INDEX IF NOT EXISTS ix_codex_worker_tasks_thread_id
    ON codex_worker_tasks (thread_id);
CREATE INDEX IF NOT EXISTS ix_gate_results_run_gate_created_at
    ON gate_results (run_id, gate_name, created_at);
CREATE INDEX IF NOT EXISTS ix_gate_results_status_created_at
    ON gate_results (status, created_at);
CREATE INDEX IF NOT EXISTS ix_artifacts_run_kind_created_at
    ON artifacts (run_id, kind, created_at);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_workflow_runs_id_not_blank'
    ) THEN
        ALTER TABLE workflow_runs
            ADD CONSTRAINT ck_workflow_runs_id_not_blank CHECK (btrim(id) <> '');
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_workflow_runs_temporal_workflow_id_not_blank'
    ) THEN
        ALTER TABLE workflow_runs
            ADD CONSTRAINT ck_workflow_runs_temporal_workflow_id_not_blank
            CHECK (btrim(temporal_workflow_id) <> '');
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_workflow_runs_status_valid'
    ) THEN
        ALTER TABLE workflow_runs
            ADD CONSTRAINT ck_workflow_runs_status_valid
            CHECK (
                status IN (
                    'intake', 'technical_review', 'technical_approved', 'technical_rejected',
                    'spec_waiting', 'spec_rejected', 'approved', 'planning', 'worker_planning',
                    'worker_executing', 'implementing', 'building', 'testing', 'reviewing',
                    'deploying', 'reporting', 'completed', 'failed', 'cancelled',
                    'temporal_start_failed'
                )
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_workflow_runs_approval_status_valid'
    ) THEN
        ALTER TABLE workflow_runs
            ADD CONSTRAINT ck_workflow_runs_approval_status_valid
            CHECK (
                approval_status IN (
                    'not_requested', 'technical_pending', 'technical_approved',
                    'technical_rejected', 'spec_pending', 'spec_approved',
                    'spec_rejected', 'cancelled'
                )
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_codex_worker_tasks_status_valid'
    ) THEN
        ALTER TABLE codex_worker_tasks
            ADD CONSTRAINT ck_codex_worker_tasks_status_valid
            CHECK (status IN ('planned', 'running', 'succeeded', 'failed', 'cancelled'));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_gate_results_status_valid'
    ) THEN
        ALTER TABLE gate_results
            ADD CONSTRAINT ck_gate_results_status_valid
            CHECK (status IN ('pending', 'passed', 'failed', 'skipped'));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_artifacts_sha256_length'
    ) THEN
        ALTER TABLE artifacts
            ADD CONSTRAINT ck_artifacts_sha256_length CHECK (char_length(sha256) = 64);
    END IF;
END $$;
