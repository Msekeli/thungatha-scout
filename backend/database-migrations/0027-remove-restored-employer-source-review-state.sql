-- Remove the review and permission columns reintroduced by migration 0026.
-- Registered employers and sources are included directly in extraction batches.
-- Historical migrations remain immutable; this migration restores the current schema.

DROP INDEX IF EXISTS employers_status_idx;
DROP INDEX IF EXISTS employer_sources_status_idx;

ALTER TABLE employers
    DROP COLUMN IF EXISTS status,
    DROP COLUMN IF EXISTS identity_evidence,
    DROP COLUMN IF EXISTS location_evidence;

ALTER TABLE employer_sources
    DROP COLUMN IF EXISTS status,
    DROP COLUMN IF EXISTS permission_status,
    DROP COLUMN IF EXISTS relationship_evidence,
    DROP COLUMN IF EXISTS verified_at;
