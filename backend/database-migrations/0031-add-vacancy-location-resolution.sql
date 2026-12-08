ALTER TABLE vacancies
    ADD COLUMN location_resolution_status TEXT,
    ADD COLUMN resolved_geoname_ids BIGINT[] NOT NULL DEFAULT '{}',
    ADD COLUMN location_resolution_evidence JSONB NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE vacancies
    ADD CONSTRAINT vacancies_location_resolution_status_check
    CHECK (
        location_resolution_status IS NULL
        OR location_resolution_status IN (
            'resolved', 'ambiguous', 'unresolved',
            'excluded_remote', 'rejected_international'
        )
    );

CREATE INDEX vacancies_location_resolution_status_idx
    ON vacancies (location_resolution_status, status);
