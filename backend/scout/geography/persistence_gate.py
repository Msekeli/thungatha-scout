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
        "location_resolution_evidence": Jsonb(
            {
                "reasons": decision.evidence,
                "locations": [
                    {
                        "raw_text": part.raw_text,
                        "status": part.status,
                        "geoname_ids": part.geoname_ids,
                        "evidence": part.evidence,
                    }
                    for part in decision.components
                ],
            }
        ),
        "vacancy_status": "active" if decision.status == "resolved" else "needs_review",
    }


def record_excluded_location(
    connection, source_id, external_job_id: str, admission: VacancyLocationAdmission
) -> None:
    decision = admission.decision
    connection.execute(
        """INSERT INTO vacancy_location_exclusions
        (source_id, external_job_id, location_text, resolution_status, evidence)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (source_id, external_job_id) DO UPDATE SET
        location_text = EXCLUDED.location_text,
        resolution_status = EXCLUDED.resolution_status,
        evidence = EXCLUDED.evidence, last_seen_at = NOW()""",
        (
            source_id,
            external_job_id,
            decision.raw_text,
            decision.status,
            Jsonb({"reasons": decision.evidence}),
        ),
    )
