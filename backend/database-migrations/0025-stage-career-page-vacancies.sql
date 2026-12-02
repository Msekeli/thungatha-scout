CREATE TABLE career_page_vacancy_staging (
    id BIGSERIAL PRIMARY KEY,
    extraction_run_id UUID NOT NULL
        REFERENCES extraction_runs(id) ON DELETE CASCADE,
    external_job_id TEXT NOT NULL,
    vacancy_payload JSONB NOT NULL
        CHECK (jsonb_typeof(vacancy_payload) = 'object'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (extraction_run_id, external_job_id)
);

CREATE INDEX career_page_vacancy_staging_run_idx
    ON career_page_vacancy_staging (extraction_run_id, id);

CREATE INDEX career_page_vacancy_staging_created_at_idx
    ON career_page_vacancy_staging (created_at);
