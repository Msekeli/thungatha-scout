CREATE TABLE geographic_locations (
    geoname_id BIGINT PRIMARY KEY,
    canonical_name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    province_name TEXT NOT NULL,
    province_code TEXT NOT NULL,
    feature_code TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    population BIGINT NOT NULL DEFAULT 0,
    source_name TEXT NOT NULL DEFAULT 'GeoNames',
    source_version TEXT NOT NULL,
    imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (latitude BETWEEN -90 AND 90),
    CHECK (longitude BETWEEN -180 AND 180)
);

CREATE INDEX geographic_locations_normalized_name_idx
    ON geographic_locations (normalized_name);

CREATE TABLE geographic_location_aliases (
    alias_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    geoname_id BIGINT NOT NULL REFERENCES geographic_locations(geoname_id)
        ON DELETE CASCADE,
    alias_name TEXT NOT NULL,
    normalized_alias TEXT NOT NULL,
    language_code TEXT,
    source_name TEXT NOT NULL DEFAULT 'GeoNames alternateNamesV2',
    auto_resolvable BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (geoname_id, normalized_alias, language_code)
);

CREATE INDEX geographic_location_aliases_normalized_idx
    ON geographic_location_aliases (normalized_alias);

CREATE TABLE geographic_reference_imports (
    source_name TEXT PRIMARY KEY,
    source_version TEXT NOT NULL,
    source_sha256 TEXT NOT NULL,
    imported_rows INTEGER NOT NULL,
    rejected_rows INTEGER NOT NULL,
    imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
