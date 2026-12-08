import hashlib
import json
from datetime import UTC, datetime
from typing import NamedTuple
from uuid import UUID

from scout.geography.persistence_gate import (
    evaluate_vacancy_location,
    load_location_references,
    location_persistence_values,
    record_excluded_location,
)
from scout.persistence.vacancy_freshness_policy import (
    effective_vacancy_date,
    is_vacancy_fresh,
)
from scout.persistence.vacancy_persistence_mapper import map_normalized_vacancy
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class InsertOnlyBatchResult(NamedTuple):
    inserted: int
    skipped_existing: int
    excluded_freshness: int
    unknown_dates: int
    excluded_location: int


class VacancyInsertOnlyOperations:
    def insert_new_batch(
        self,
        employer_id: UUID,
        source_id: UUID,
        source_url: str,
        vacancies: list[NormalizedVacancy],
        now: datetime | None = None,
    ) -> InsertOnlyBatchResult:
        inserted = skipped = excluded = unknown = excluded_location = 0
        current_time = now or datetime.now(UTC)
        references = None
        for vacancy in vacancies:
            effective_date = effective_vacancy_date(
                vacancy.published_at, vacancy.source_updated_at
            )
            if not is_vacancy_fresh(
                vacancy.published_at, vacancy.source_updated_at, current_time
            ):
                excluded += 1
                continue
            if references is None:
                references = load_location_references(self._connection)
            admission = evaluate_vacancy_location(vacancy.location_text, references)
            if not admission.admitted:
                record_excluded_location(
                    self._connection, source_id, vacancy.external_job_id, admission
                )
                excluded_location += 1
                continue
            raw = json.dumps(vacancy.raw_payload, sort_keys=True, separators=(",", ":"))
            fingerprint = hashlib.sha256(raw.encode()).hexdigest()
            values = map_normalized_vacancy(
                employer_id, source_id, source_url, vacancy, fingerprint
            )
            values.update(location_persistence_values(admission))
            row = self._connection.execute(
                """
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
                    %(office)s, %(source_url)s, %(application_url)s,
                    %(published_at)s, %(source_updated_at)s, %(raw_payload)s,
                    %(fingerprint)s, %(vacancy_status)s, %(location_resolution_status)s,
                    %(resolved_geoname_ids)s, %(location_resolution_evidence)s
                )
                ON CONFLICT (source_id, external_job_id) DO NOTHING
                RETURNING id
                """,
                values,
            ).fetchone()
            if row is None:
                skipped += 1
            else:
                inserted += 1
                unknown += effective_date is None
        return InsertOnlyBatchResult(
            inserted, skipped, excluded, unknown, excluded_location
        )
