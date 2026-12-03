-- Restore employer/source review and permission state removed by migration 0010.
-- Existing records remain unapproved and permission-unknown until explicitly reviewed.

ALTER TABLE employers
    ADD COLUMN status TEXT NOT NULL DEFAULT 'discovered'
        CHECK (status IN (
            'discovered',
            'pending_review',
            'approved',
            'rejected',
            'needs_review',
            'inactive'
        )),
    ADD COLUMN identity_evidence JSONB NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(identity_evidence) = 'array'),
    ADD COLUMN location_evidence JSONB NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(location_evidence) = 'array');

CREATE INDEX employers_status_idx ON employers (status);

ALTER TABLE employer_sources
    ADD COLUMN status TEXT NOT NULL DEFAULT 'discovered'
        CHECK (status IN (
            'discovered',
            'pending_verification',
            'verified',
            'temporarily_unavailable',
            'invalid',
            'needs_review',
            'inactive'
        )),
    ADD COLUMN permission_status TEXT NOT NULL DEFAULT 'unknown'
        CHECK (permission_status IN (
            'unknown',
            'allowed',
            'restricted',
            'needs_review'
        )),
    ADD COLUMN relationship_evidence JSONB NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(relationship_evidence) = 'array'),
    ADD COLUMN verified_at TIMESTAMPTZ;

CREATE INDEX employer_sources_status_idx ON employer_sources (status);
