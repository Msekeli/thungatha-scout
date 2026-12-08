import csv
import re
from pathlib import Path

NORMALIZE = re.compile(r"[^a-z0-9]+")


def normalized(value: str) -> str:
    return NORMALIZE.sub(" ", value.casefold()).strip()


def approved_alias_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            if (
                row.get("review_status") == "approved"
                and row.get("alias_name", "").strip()
            ):
                yield row


def import_aliases(connection, path: Path) -> tuple[int, int]:
    accepted = rejected = 0
    for row in approved_alias_rows(path):
        try:
            alias = row["alias_name"].strip()
            connection.execute(
                """INSERT INTO geographic_location_aliases
                (geoname_id, alias_name, normalized_alias, language_code, auto_resolvable)
                VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO UPDATE SET
                alias_name=EXCLUDED.alias_name, auto_resolvable=EXCLUDED.auto_resolvable""",
                (
                    int(row["geoname_id"]),
                    alias,
                    normalized(alias),
                    row.get("language_code") or None,
                    row.get("auto_resolvable", "").casefold() == "true",
                ),
            )
            accepted += 1
        except (KeyError, TypeError, ValueError):
            rejected += 1
    return accepted, rejected
