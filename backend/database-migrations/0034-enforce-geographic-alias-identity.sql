-- Treat NULL and empty GeoNames language codes as the same alias identity.
-- Resolve the generated constraint name from PostgreSQL instead of assuming
-- how the server truncated its automatically generated identifier.
DO $$
DECLARE
    alias_constraint TEXT;
BEGIN
    SELECT conname
    INTO alias_constraint
    FROM pg_constraint
    WHERE conrelid = 'geographic_location_aliases'::regclass
      AND contype = 'u'
      AND pg_get_constraintdef(oid) =
          'UNIQUE (geoname_id, normalized_alias, language_code)';

    IF alias_constraint IS NULL THEN
        RAISE EXCEPTION 'Expected geographic alias unique constraint was not found';
    END IF;

    EXECUTE format(
        'ALTER TABLE geographic_location_aliases DROP CONSTRAINT %I',
        alias_constraint
    );
END
$$;

CREATE UNIQUE INDEX geographic_location_aliases_identity_idx
    ON geographic_location_aliases (
        geoname_id,
        normalized_alias,
        COALESCE(language_code, '')
    );
