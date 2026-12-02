import hashlib
import json
from datetime import datetime, timedelta, timezone
from uuid import UUID

from scout.ats_adapters.ats_adapter_contracts import NormalizedVacancy
from scout.geography import is_south_african_location
from scout.persistence.vacancy_persistence_mapper import map_normalized_vacancy

MAX_VACANCY_AGE_DAYS = 35


def is_eligible_by_update_date(
    updated_at: datetime | None, now: datetime | None = None
) -> bool:
    if updated_at is None:
        return True
    current_time = now or datetime.now(timezone.utc)
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)
    return updated_at >= current_time - timedelta(days=MAX_VACANCY_AGE_DAYS)


class VacancyIngestionOperations:
    def upsert_batch(
        self,
        employer_id: UUID,
        source_id: UUID,
        source_url: str,
        vacancies: list[NormalizedVacancy],
    ) -> tuple[int, int]:
        inserted = updated = 0
        for vacancy in vacancies:
            if not is_eligible_by_update_date(vacancy.source_updated_at):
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
                RETURNING (xmax = 0) AS inserted
                """,
                values,
            ).fetchone()
            if row["inserted"]:
                inserted += 1
            else:
                updated += 1
        return inserted, updated
