LOCATION_UPSERT_SQL = (
    "CASE WHEN EXCLUDED.location_text IS NULL OR BTRIM(EXCLUDED.location_text) = '' "
    "OR LOWER(BTRIM(EXCLUDED.location_text)) IN "
    "('unknown', 'unknown location', 'location unknown', 'unclassified', "
    "'unclassified location', 'n/a', 'na', 'not specified', 'unspecified', "
    "'not available', 'to be determined', 'tbd') "
    "THEN vacancies.location_text ELSE EXCLUDED.location_text END"
)
