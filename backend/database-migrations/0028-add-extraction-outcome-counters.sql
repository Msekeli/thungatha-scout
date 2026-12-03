ALTER TABLE extraction_runs
    ADD COLUMN jobs_unchanged INTEGER NOT NULL DEFAULT 0 CHECK (jobs_unchanged >= 0),
    ADD COLUMN jobs_excluded_freshness INTEGER NOT NULL DEFAULT 0
        CHECK (jobs_excluded_freshness >= 0),
    ADD COLUMN jobs_excluded_location INTEGER NOT NULL DEFAULT 0
        CHECK (jobs_excluded_location >= 0);

ALTER TABLE extraction_batches
    ADD COLUMN vacancies_unchanged INTEGER NOT NULL DEFAULT 0
        CHECK (vacancies_unchanged >= 0),
    ADD COLUMN vacancies_excluded_freshness INTEGER NOT NULL DEFAULT 0
        CHECK (vacancies_excluded_freshness >= 0),
    ADD COLUMN vacancies_excluded_location INTEGER NOT NULL DEFAULT 0
        CHECK (vacancies_excluded_location >= 0);
