import csv
import os
import tempfile
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from scout.persistence.geographic_alias_import import import_aliases
from scout.persistence.migration_runner import apply_migrations


def main() -> None:
    database_url = os.environ["SCOUT_TEST_DATABASE_URL"]
    with psycopg.connect(database_url, row_factory=dict_row, sslmode="disable") as db:
        applied = apply_migrations(db)
        db.execute(
            """INSERT INTO geographic_locations
            (geoname_id, canonical_name, normalized_name, province_name,
             province_code, feature_code, latitude, longitude, source_version)
            VALUES (999999999, 'Test Place', 'test place', 'Western Cape',
                    'WC', 'PPL', -33.9, 18.4, 'test')"""
        )
        with tempfile.TemporaryDirectory() as directory:
            aliases = Path(directory) / "aliases.csv"
            with aliases.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(
                    stream, fieldnames=["geoname_id", "alias_name", "language_code"]
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "geoname_id": 999999999,
                        "alias_name": "Test Place Alias",
                        "language_code": "",
                    }
                )
            assert import_aliases(db, aliases) == (1, 0)
            assert import_aliases(db, aliases) == (1, 0)
        count = db.execute(
            """SELECT COUNT(*) AS total FROM geographic_location_aliases
            WHERE geoname_id = 999999999 AND normalized_alias = 'test place alias'"""
        ).fetchone()["total"]
        assert count == 1, "Neutral-language alias upsert is not idempotent"
        status_check = db.execute(
            """SELECT pg_get_constraintdef(oid) AS definition
            FROM pg_constraint WHERE conname = 'vacancies_status_check'"""
        ).fetchone()
        assert status_check and "excluded_location" in status_check["definition"]
        assert "0034" in applied, "Geographic alias identity migration was not applied"
        print(
            f"Applied {len(applied)} migrations; REC-09 schema and alias upsert verified."
        )


if __name__ == "__main__":
    main()
