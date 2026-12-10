import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID

from scout.geography.persistence_gate import (
    clear_excluded_location,
    evaluate_vacancy_location,
    load_location_references,
    location_persistence_values,
    record_excluded_location,
)
from scout.persistence.vacancy_description_operations import DescriptionOperations
from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.persistence.vacancy_upsert_sql import VACANCY_UPSERT_SQL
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
        inserted = updated = excluded_location = 0
        current_time = now or datetime.now(UTC)
        references = None
        for vacancy in vacancies:
            if not is_vacancy_fresh(
                vacancy.published_at,
                vacancy.source_updated_at,
                current_time,
            ):
                continue
            if references is None:
                references = load_location_references(self._connection)
            admission = evaluate_vacancy_location(vacancy.location_text, references)
            if admission.admitted:
                clear_excluded_location(
                    self._connection, source_id, vacancy.external_job_id
                )
            else:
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
            row = self._connection.execute(VACANCY_UPSERT_SQL, values).fetchone()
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
        self.excluded_location = excluded_location
        return inserted, updated
