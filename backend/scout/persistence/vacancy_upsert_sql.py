from scout.persistence.vacancy_location_upsert_policy import LOCATION_UPSERT_SQL

VACANCY_UPSERT_SQL = f"""
INSERT INTO vacancies (
    employer_id, source_id, external_job_id, title, description,
    location_text, department, office, source_url, application_url,
    published_at, source_updated_at, raw_payload, content_fingerprint,
    status, location_resolution_status, resolved_geoname_ids,
    location_resolution_evidence
)
VALUES (
    %(employer_id)s, %(source_id)s, %(external_job_id)s,
    %(title)s, %(description)s, %(location_text)s, %(department)s,
    %(office)s, %(source_url)s, %(application_url)s, %(published_at)s,
    %(source_updated_at)s, %(raw_payload)s, %(fingerprint)s,
    %(vacancy_status)s, %(location_resolution_status)s,
    %(resolved_geoname_ids)s, %(location_resolution_evidence)s
)
ON CONFLICT (source_id, external_job_id) DO UPDATE SET
    title = EXCLUDED.title, description = EXCLUDED.description,
    location_text = {LOCATION_UPSERT_SQL},
    department = EXCLUDED.department, office = EXCLUDED.office,
    application_url = EXCLUDED.application_url,
    published_at = EXCLUDED.published_at,
    source_updated_at = EXCLUDED.source_updated_at,
    raw_payload = EXCLUDED.raw_payload,
    content_fingerprint = EXCLUDED.content_fingerprint,
    last_seen_at = NOW(), last_checked_at = NOW(),
    status = EXCLUDED.status,
    location_resolution_status = EXCLUDED.location_resolution_status,
    resolved_geoname_ids = EXCLUDED.resolved_geoname_ids,
    location_resolution_evidence = EXCLUDED.location_resolution_evidence,
    archived_at = NULL,
    archived_reason = NULL, updated_at = NOW()
WHERE ROW(
    vacancies.title, vacancies.description, vacancies.location_text,
    vacancies.department, vacancies.office, vacancies.application_url,
    vacancies.published_at, vacancies.source_updated_at, vacancies.status,
    vacancies.location_resolution_status, vacancies.resolved_geoname_ids,
    vacancies.location_resolution_evidence
) IS DISTINCT FROM ROW(
    EXCLUDED.title, EXCLUDED.description, {LOCATION_UPSERT_SQL},
    EXCLUDED.department, EXCLUDED.office, EXCLUDED.application_url,
    EXCLUDED.published_at, EXCLUDED.source_updated_at, EXCLUDED.status,
    EXCLUDED.location_resolution_status, EXCLUDED.resolved_geoname_ids,
    EXCLUDED.location_resolution_evidence
)
RETURNING (xmax = 0) AS inserted
"""
