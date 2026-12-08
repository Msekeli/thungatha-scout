-- Treat NULL and empty GeoNames language codes as the same alias identity.
-- The original nullable UNIQUE constraint treats NULL values as distinct.
ALTER TABLE geographic_location_aliases
    DROP CONSTRAINT geographic_location_aliases_geoname_id_normalized_alias_language_code_key;

CREATE UNIQUE INDEX geographic_location_aliases_identity_idx
    ON geographic_location_aliases (
        geoname_id,
        normalized_alias,
        COALESCE(language_code, '')
    );
