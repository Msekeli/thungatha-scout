import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID

from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.persistence.vacancy_persistence_mapper import map_normalized_vacancy
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class VacancyInsertOnlyOperations:
    def insert_new_batch(
        self,
        employer_id: UUID,
        source_id: UUID,
        source_url: str,
        vacancies: list[NormalizedVacancy],
        now: datetime | None = None,
    ) -> tuple[int, int]:
        inserted = 0
        current_time = now or datetime.now(UTC)
        for vacancy in vacancies:
            if not is_vacancy_fresh(
                vacancy.published_at, vacancy.source_updated_at, current_time
            ):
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
                    %(published_at)s, %(source_updated_at)s, %(raw_payload)s,
                    %(fingerprint)s
                )
                ON CONFLICT (source_id, external_job_id) DO NOTHING
                RETURNING id
                """,
                values,
            ).fetchone()
            if row is not None:
                inserted += 1
        return inserted, 0
