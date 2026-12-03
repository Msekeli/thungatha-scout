import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID

from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.persistence.vacancy_persistence_mapper import map_normalized_vacancy
from scout.persistence.vacancy_retention_operations import VacancyRetentionOperations
from scout.vacancies.geography import is_south_african_location
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class VacancyIngestionOperations(VacancyRetentionOperations):
    def upsert_batch(
        self,
        employer_id: UUID,
        source_id: UUID,
        source_url: str,
        vacancies: list[NormalizedVacancy],
        cleanup_expired: bool = True,
    ) -> tuple[int, int]:
        inserted = updated = 0
        for vacancy in vacancies:
            if not is_vacancy_fresh(
                vacancy.published_at,
                vacancy.source_updated_at,
                datetime.now(UTC),
            ):
                continue
            if not is_south_african_location(vacancy.location_text):
                self._connection.execute(
                    "DELETE FROM vacancies WHERE source_id = %s AND external_job_id = %s",
                    (source_id, vacancy.external_job_id),
                )
                continue
            raw = json.dumps(vacancy.raw_payload, sort_keys=True, separators=(",", ":"))
            fingerprint = hashlib.sha256(raw.encode()).hexdigest()
            values = map_normalized_vacancy(
                employer_id, source_id, source_url, vacancy, fingerprint
            )
            row = self._connection.execute(
                """
                INSERT INTO vacancies (
                    employer_id, source_id, external_job_id, title, description,
                    location_text, department, office, source_url, application_url,
                    published_at, source_updated_at, raw_payload, content_fingerprint
                )
                VALUES (
                    %(employer_id)s, %(source_id)s, %(external_job_id)s,
                    %(title)s, %(description)s, %(location_text)s, %(department)s,
                    %(office)s, %(source_url)s, %(application_url)s,
                    %(published_at)s, %(source_updated_at)s, %(raw_payload)s, %(fingerprint)s
                )
                ON CONFLICT (source_id, external_job_id) DO UPDATE SET
                    title = EXCLUDED.title, description = EXCLUDED.description,
                    location_text = EXCLUDED.location_text,
                    department = EXCLUDED.department, office = EXCLUDED.office,
                    application_url = EXCLUDED.application_url,
                    published_at = EXCLUDED.published_at,
                    source_updated_at = EXCLUDED.source_updated_at,
                    raw_payload = EXCLUDED.raw_payload,
                    content_fingerprint = EXCLUDED.content_fingerprint,
                    last_seen_at = NOW(), last_checked_at = NOW(),
                    status = 'active', archived_at = NULL,
                    archived_reason = NULL, updated_at = NOW()
                WHERE ROW(
                    vacancies.title, vacancies.description, vacancies.location_text,
                    vacancies.department, vacancies.office, vacancies.application_url,
                    vacancies.published_at, vacancies.source_updated_at
                ) IS DISTINCT FROM ROW(
                    EXCLUDED.title, EXCLUDED.description, EXCLUDED.location_text,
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
                    "last_seen_at = NOW(), last_checked_at = NOW(), status = 'active', "
                    "archived_at = NULL, archived_reason = NULL "
                    "WHERE source_id = %s AND external_job_id = %s",
                    (
                        values["raw_payload"],
                        fingerprint,
                        source_id,
                        vacancy.external_job_id,
                    ),
                )
            elif row["inserted"]:
                inserted += 1
            else:
                updated += 1
        if cleanup_expired:
            self.delete_expired_vacancies(source_id)
        return inserted, updated

    def update_descriptions(
        self, source_id: UUID, vacancies: list[NormalizedVacancy]
    ) -> None:
        for vacancy in vacancies:
            self._connection.execute(
                "UPDATE vacancies SET description = %s, updated_at = NOW() "
                "WHERE source_id = %s AND external_job_id = %s",
                (vacancy.description, source_id, vacancy.external_job_id),
            )
