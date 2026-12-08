CREATE TABLE vacancy_location_exclusions (
    id BIGSERIAL PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES employer_sources(id) ON DELETE RESTRICT,
    external_job_id TEXT NOT NULL,
    location_text TEXT,
    resolution_status TEXT NOT NULL CHECK (
        resolution_status IN (
            'ambiguous', 'unresolved', 'excluded_remote', 'rejected_international'
        )
    ),
    evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_id, external_job_id)
);

CREATE INDEX vacancy_location_exclusions_status_idx
    ON vacancy_location_exclusions (resolution_status, last_seen_at DESC);
