from dataclasses import dataclass

from psycopg.types.json import Jsonb

from scout.geography.location_resolution import (
    LocationDecision,
    LocationReference,
    resolve_location,
)


@dataclass(frozen=True)
class VacancyLocationAdmission:
    decision: LocationDecision
    admitted: bool


def load_location_references(connection) -> list[LocationReference]:
    rows = connection.execute(
        "SELECT geoname_id, canonical_name, province_name FROM geographic_locations"
    ).fetchall()
    return [
        LocationReference(
            row["geoname_id"], row["canonical_name"], row["province_name"]
        )
        for row in rows
    ]


def evaluate_vacancy_location(
    raw_text: str | None, references: list[LocationReference]
) -> VacancyLocationAdmission:
    decision = resolve_location(raw_text, references)
    return VacancyLocationAdmission(
        decision,
        decision.status not in ("excluded_remote", "rejected_international"),
    )


def location_persistence_values(admission: VacancyLocationAdmission) -> dict:
    decision = admission.decision
    return {
        "location_resolution_status": decision.status,
        "resolved_geoname_ids": decision.geoname_ids,
        "location_resolution_evidence": Jsonb({"reasons": decision.evidence}),
        "vacancy_status": "active" if decision.status == "resolved" else "needs_review",
    }
