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
            "raw_text": p.raw_text,
            "status": p.status,
            "geoname_ids": p.geoname_ids,
            "evidence": p.evidence,
        }
        for p in decision.components
    ]
    return {
        "location_resolution_status": decision.status,
        "resolved_geoname_ids": decision.geoname_ids,
        "location_resolution_evidence": Jsonb(
            {"reasons": decision.evidence, "locations": locations}
        ),
        "vacancy_status": "active" if admission.admitted else "excluded_location",
    }


def record_excluded_location(connection, source_id, external_job_id, admission):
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
            Jsonb(
                {
                    "reasons": decision.evidence,
                    "locations": [
                        {
                            "raw_text": p.raw_text,
                            "status": p.status,
                            "geoname_ids": p.geoname_ids,
                            "evidence": p.evidence,
                        }
                        for p in decision.components
                    ],
                }
            ),
        ),
    )


def clear_excluded_location(connection, source_id, external_job_id):
    connection.execute(
        """DELETE FROM vacancy_location_exclusions
        WHERE source_id = %s AND external_job_id = %s""",
        (source_id, external_job_id),
    )
