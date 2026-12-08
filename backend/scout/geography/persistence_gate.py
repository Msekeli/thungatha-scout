from dataclasses import dataclass
from typing import Any

from scout.geography.location_resolution import LocationReference, resolve_location


@dataclass(frozen=True)
class VacancyLocationAdmission:
    decision: Any
    admitted: bool


def evaluate_vacancy_location(connection, raw_text: str | None) -> VacancyLocationAdmission:
    rows = connection.execute(
        "SELECT geoname_id, canonical_name, province_name FROM geographic_locations"
    ).fetchall()
    references = [
        LocationReference(row["geoname_id"], row["canonical_name"], row["province_name"])
        for row in rows
    ]
    decision = resolve_location(raw_text, references)
    return VacancyLocationAdmission(
        decision,
        decision.status not in ("excluded_remote", "rejected_international"),
    )


def location_persistence_values(admission: VacancyLocationAdmission) -> dict[str, Any]:
    decision = admission.decision
    return {
        "location_resolution_status": decision.status,
        "resolved_geoname_ids": list(decision.geoname_ids),
        "location_resolution_evidence": {"reasons": list(decision.evidence)},
        "vacancy_status": "active" if decision.status == "resolved" else "needs_review",
    }
