import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from scout.geography.persistence_gate import load_location_references
from scout.geography.location_resolution import resolve_location
from scout.persistence.database_connection import get_database_connection


def build_report(connection) -> dict:
    connection.execute("SET TRANSACTION READ ONLY")
    references = load_location_references(connection)
    rows = connection.execute(
        """SELECT location_text, status, COUNT(*) AS vacancy_count
        FROM vacancies GROUP BY location_text, status
        ORDER BY vacancy_count DESC, location_text"""
    ).fetchall()
    locations = []
    matrix = {}
    for row in rows:
        decision = resolve_location(row["location_text"], references)
        key = f"{row['status']}:{decision.status}"
        matrix[key] = matrix.get(key, 0) + row["vacancy_count"]
        locations.append(
            {
                "location_text": row["location_text"],
                "current_status": row["status"],
                "geography_status": decision.status,
                "vacancy_count": row["vacancy_count"],
                "resolved_geoname_ids": decision.geoname_ids,
                "evidence": decision.evidence,
            }
        )
    sizes = connection.execute(
        """SELECT relation.relname, pg_total_relation_size(relation.oid) AS total_bytes
        FROM pg_class relation
        JOIN pg_namespace namespace ON namespace.oid = relation.relnamespace
        WHERE namespace.nspname = current_schema()
        AND relation.relname = ANY(%s) ORDER BY relation.relname""",
        (
            [
                "geographic_locations",
                "geographic_location_aliases",
                "geographic_reference_imports",
                "vacancy_location_exclusions",
            ],
        ),
    ).fetchall()
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "reference_location_count": len(references),
        "vacancy_count": sum(row["vacancy_count"] for row in rows),
        "status_matrix": matrix,
        "geographic_table_sizes": sizes,
        "location_groups": locations,
        "read_only": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Read-only REC-09 vacancy impact report"
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with get_database_connection() as connection:
        report = build_report(connection)
    rendered = json.dumps(report, indent=2, default=str)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"Wrote read-only geography impact report to {args.output}")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
