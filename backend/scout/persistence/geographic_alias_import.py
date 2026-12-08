import csv
from pathlib import Path

from scout.geography.location_resolution_rules import normalize_location


def alias_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        yield from csv.DictReader(source)


def import_aliases(connection, path: Path) -> tuple[int, int]:
    accepted = rejected = 0
    for row in alias_rows(path):
        try:
            alias = row["alias_name"].strip()
            if not alias:
                continue
            connection.execute(
                """INSERT INTO geographic_location_aliases
                (geoname_id, alias_name, normalized_alias, language_code, auto_resolvable)
                VALUES (%s,%s,%s,%s,TRUE)
                ON CONFLICT (
                    geoname_id, normalized_alias, (COALESCE(language_code, ''))
                ) DO UPDATE SET
                alias_name=EXCLUDED.alias_name, normalized_alias=EXCLUDED.normalized_alias,
                language_code=EXCLUDED.language_code, auto_resolvable=TRUE""",
                (
                    int(row["geoname_id"]),
                    alias,
                    normalize_location(alias),
                    row.get("language_code") or None,
                ),
            )
            accepted += 1
        except (KeyError, TypeError, ValueError):
            rejected += 1
    return accepted, rejected
