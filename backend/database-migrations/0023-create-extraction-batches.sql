CREATE TABLE extraction_batches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key TEXT NOT NULL UNIQUE,
    state TEXT NOT NULL CHECK (state IN (
        'queued', 'running', 'pause_requested', 'paused',
        'cancel_requested', 'cancelled', 'succeeded',
        'partial', 'failed', 'interrupted'
    )),
    source_snapshot JSONB NOT NULL
        CHECK (jsonb_typeof(source_snapshot) = 'array'),
    source_count INTEGER NOT NULL CHECK (source_count >= 0),
    completed_sources INTEGER NOT NULL DEFAULT 0 CHECK (completed_sources >= 0),
    successful_sources INTEGER NOT NULL DEFAULT 0 CHECK (successful_sources >= 0),
    failed_sources INTEGER NOT NULL DEFAULT 0 CHECK (failed_sources >= 0),
    vacancies_received INTEGER NOT NULL DEFAULT 0 CHECK (vacancies_received >= 0),
    vacancies_inserted INTEGER NOT NULL DEFAULT 0 CHECK (vacancies_inserted >= 0),
    vacancies_updated INTEGER NOT NULL DEFAULT 0 CHECK (vacancies_updated >= 0),
    vacancies_added INTEGER NOT NULL DEFAULT 0 CHECK (vacancies_added >= 0),
    vacancies_missing INTEGER NOT NULL DEFAULT 0 CHECK (vacancies_missing >= 0),
    baseline_sources INTEGER NOT NULL DEFAULT 0 CHECK (baseline_sources >= 0),
    current_source_id UUID REFERENCES employer_sources(id) ON DELETE RESTRICT,
    current_stage TEXT,
    worker_token UUID,
    heartbeat_at TIMESTAMPTZ,
    pause_requested_at TIMESTAMPTZ,
    cancel_requested_at TIMESTAMPTZ,
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    detail TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX extraction_batches_one_active_idx
    ON extraction_batches ((1))
    WHERE state IN (
        'queued', 'running', 'pause_requested', 'paused', 'cancel_requested'
    );

ALTER TABLE extraction_runs
    ADD COLUMN batch_id UUID REFERENCES extraction_batches(id) ON DELETE RESTRICT,
    ADD COLUMN batch_source_id UUID REFERENCES employer_sources(id) ON DELETE RESTRICT;

CREATE INDEX extraction_runs_batch_id_idx ON extraction_runs (batch_id);
CREATE INDEX extraction_runs_batch_source_idx
    ON extraction_runs (batch_id, batch_source_id, started_at DESC);
