from collections.abc import Mapping
from typing import Any

from scout.persistence.vacancy_freshness_policy import parse_source_date
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class VacancyExtractionQualityDiagnostics:
    def __init__(self) -> None:
        self.counts = {
            "normalized_received": 0,
            "missing_published_at": 0,
            "missing_source_updated_at": 0,
            "missing_both_dates": 0,
            "invalid_published_at": 0,
            "invalid_source_updated_at": 0,
            "missing_description": 0,
            "description_under_200_chars": 0,
            "description_characters_total": 0,
            "payload_has_requirements_key": 0,
            "payload_has_responsibilities_key": 0,
        }

    def record(self, vacancy: NormalizedVacancy) -> None:
        stats = self.counts
        stats["normalized_received"] += 1
        published = parse_source_date(vacancy.published_at)
        updated = parse_source_date(vacancy.source_updated_at)
        stats["missing_published_at"] += vacancy.published_at is None
        stats["missing_source_updated_at"] += vacancy.source_updated_at is None
        stats["invalid_published_at"] += (
            vacancy.published_at is not None and published is None
        )
        stats["invalid_source_updated_at"] += (
            vacancy.source_updated_at is not None and updated is None
        )
        stats["missing_both_dates"] += published is None and updated is None
        description = (vacancy.description or "").strip()
        stats["missing_description"] += not bool(description)
        stats["description_under_200_chars"] += 0 < len(description) < 200
        stats["description_characters_total"] += len(description)
        keys = _payload_keys(vacancy.raw_payload)
        stats["payload_has_requirements_key"] += bool(
            keys & {"requirement", "requirements", "qualifications"}
        )
        stats["payload_has_responsibilities_key"] += bool(
            keys & {"responsibility", "responsibilities", "duties"}
        )

    def snapshot(self) -> dict[str, Any]:
        stats = dict(self.counts)
        count = stats["normalized_received"]
        stats["average_description_characters"] = (
            round(stats["description_characters_total"] / count, 1) if count else 0
        )
        return stats


def _payload_keys(value: Any) -> set[str]:
    if isinstance(value, Mapping):
        nested = set().union(*(_payload_keys(item) for item in value.values()))
        return {str(key).lower() for key in value} | nested
    if isinstance(value, list):
        return set().union(*(_payload_keys(item) for item in value)) if value else set()
    return set()
