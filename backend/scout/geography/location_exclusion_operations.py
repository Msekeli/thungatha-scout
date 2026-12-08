from psycopg.types.json import Jsonb


def record_excluded_location(connection, source_id, external_job_id, admission):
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
            Jsonb({"reasons": decision.evidence, "locations": locations}),
        ),
    )


def clear_excluded_location(connection, source_id, external_job_id):
    connection.execute(
        """DELETE FROM vacancy_location_exclusions
        WHERE source_id = %s AND external_job_id = %s""",
        (source_id, external_job_id),
    )
