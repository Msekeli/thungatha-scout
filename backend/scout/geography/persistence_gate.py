from dataclasses import dataclass

from psycopg.types.json import Jsonb

from scout.geography.location_exclusion_operations import (
    clear_excluded_location,
    record_excluded_location,
)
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
        """SELECT l.geoname_id, l.canonical_name, l.province_name,
        array_remove(array_agg(a.normalized_alias), NULL) AS aliases
        FROM geographic_locations l LEFT JOIN geographic_location_aliases a
        ON a.geoname_id = l.geoname_id AND a.auto_resolvable = TRUE
        GROUP BY l.geoname_id, l.canonical_name, l.province_name"""
    ).fetchall()
    return [
        LocationReference(
            row["geoname_id"],
            row["canonical_name"],
            row["province_name"],
            tuple(row.get("aliases") or ()),
        )
        for row in rows
    ]


def evaluate_vacancy_location(raw_text, references):
    decision = resolve_location(raw_text, references)
    return VacancyLocationAdmission(decision, decision.status == "resolved")


def location_persistence_values(admission: VacancyLocationAdmission) -> dict:
    decision = admission.decision
    locations = [
        {
            "raw_text": part.raw_text,
            "status": part.status,
            "geoname_ids": part.geoname_ids,
            "evidence": part.evidence,
        }
        for part in decision.components
    ]
    return {
        "location_resolution_status": decision.status,
        "resolved_geoname_ids": decision.geoname_ids,
        "location_resolution_evidence": Jsonb(
            {"reasons": decision.evidence, "locations": locations}
        ),
        "vacancy_status": "active" if admission.admitted else "excluded_location",
    }
