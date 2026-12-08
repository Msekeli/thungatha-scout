import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID

from scout.geography.persistence_gate import (
    evaluate_vacancy_location,
    location_persistence_values,
)
from scout.persistence.vacancy_description_operations import DescriptionOperations
from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.persistence.vacancy_location_upsert_policy import LOCATION_UPSERT_SQL
from scout.persistence.vacancy_persistence_mapper import map_normalized_vacancy
from scout.persistence.vacancy_retention_operations import VacancyRetentionOperations
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class VacancyIngestionOperations(VacancyRetentionOperations, DescriptionOperations):
    def upsert_batch(
        self,
        employer_id: UUID,
        source_id: UUID,
        source_url: str,
        vacancies: list[NormalizedVacancy],
        now: datetime | None = None,
    ) -> tuple[int, int]:
        inserted = updated = 0
        current_time = now or datetime.now(UTC)
        for vacancy in vacancies:
            if not is_vacancy_fresh(
                vacancy.published_at,
                vacancy.source_updated_at,
                current_time,
            ):
                continue
            admission = evaluate_vacancy_location(
                self._connection, vacancy.location_text
            )
            if not admission.admitted:
                continue
            raw = json.dumps(vacancy.raw_payload, sort_keys=True, separators=(",", ":"))
            fingerprint = hashlib.sha256(raw.encode()).hexdigest()
            values = map_normalized_vacancy(
                employer_id, source_id, source_url, vacancy, fingerprint
            )
            values.update(location_persistence_values(admission))
            row = self._connection.execute(
                f"""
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
                    vacancies.published_at, vacancies.source_updated_at
                ) IS DISTINCT FROM ROW(
                    EXCLUDED.title, EXCLUDED.description, {LOCATION_UPSERT_SQL},
                    EXCLUDED.department, EXCLUDED.office, EXCLUDED.application_url,
                    EXCLUDED.published_at, EXCLUDED.source_updated_at
                )
                RETURNING (xmax = 0) AS inserted
                """,
                values,
            ).fetchone()
            if row is None:
                self._connection.execute(
                    "UPDATE vacancies SET raw_payload = %s, content_fingerprint = %s, "
                    "last_seen_at = NOW(), last_checked_at = NOW(), status = %s, "
                    "location_resolution_status = %s, resolved_geoname_ids = %s, "
                    "location_resolution_evidence = %s, "
                    "archived_at = NULL, archived_reason = NULL "
                    "WHERE source_id = %s AND external_job_id = %s",
                    (
                        values["raw_payload"],
                        fingerprint,
                        values["vacancy_status"],
                        values["location_resolution_status"],
                        values["resolved_geoname_ids"],
                        values["location_resolution_evidence"],
                        source_id,
                        vacancy.external_job_id,
                    ),
                )
            elif row["inserted"]:
                inserted += 1
            else:
                updated += 1
        return inserted, updated
