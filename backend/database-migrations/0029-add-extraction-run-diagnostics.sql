ALTER TABLE extraction_runs
    ADD COLUMN diagnostics JSONB NOT NULL DEFAULT '{}'::jsonb
    CHECK (jsonb_typeof(diagnostics) = 'object');
