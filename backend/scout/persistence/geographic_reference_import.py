import csv
import hashlib
import re
from pathlib import Path

from scout.persistence.database_connection import get_database_connection

NORMALIZE = re.compile(r"[^a-z0-9]+")
FEATURE_CODES = {"PPL", "PPLA", "PPLA2", "PPLA3", "PPLC", "PPLF", "PPLL", "PPLX"}


def normalized(value: str) -> str:
    return NORMALIZE.sub(" ", value.casefold()).strip()


def approved_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            if (
                row.get("review_status") == "approved"
                and row.get("category") == "populated_place"
                and row.get("feature_code") in FEATURE_CODES
            ):
                yield row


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
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT DO UPDATE SET alias_name=EXCLUDED.alias_name,
                auto_resolvable=EXCLUDED.auto_resolvable""",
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


def import_reference(path: Path, version: str, aliases_path: Path | None = None):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    accepted = rejected = alias_count = alias_rejected = 0
    with get_database_connection() as connection, connection.transaction():
        for row in approved_rows(path):
            try:
                values = (
                    int(row["geoname_id"]),
                    row["name"],
                    normalized(row["name"]),
                    row["province_name"],
                    row["province_code"],
                    row["feature_code"],
                    float(row["latitude"]),
                    float(row["longitude"]),
                    int(row["population"] or 0),
                    version,
                )
                connection.execute(
                    """INSERT INTO geographic_locations
                    (geoname_id, canonical_name, normalized_name, province_name,
                     province_code, feature_code, latitude, longitude, population,
                     source_version) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (geoname_id) DO UPDATE SET
                    canonical_name=EXCLUDED.canonical_name, normalized_name=EXCLUDED.normalized_name,
                    province_name=EXCLUDED.province_name, province_code=EXCLUDED.province_code,
                    feature_code=EXCLUDED.feature_code, latitude=EXCLUDED.latitude,
                    longitude=EXCLUDED.longitude, population=EXCLUDED.population,
                    source_version=EXCLUDED.source_version, imported_at=NOW()""",
                    values,
                )
                accepted += 1
            except (KeyError, TypeError, ValueError):
                rejected += 1
        _record_import(
            connection,
            "reviewed-location-classification-csv",
            version,
            digest,
            accepted,
            rejected,
        )
        if aliases_path:
            alias_count, alias_rejected = import_aliases(connection, aliases_path)
            alias_digest = hashlib.sha256(aliases_path.read_bytes()).hexdigest()
            _record_import(
                connection,
                "reviewed-location-aliases-csv",
                version,
                alias_digest,
                alias_count,
                alias_rejected,
            )
    return accepted, rejected, alias_count, alias_rejected


def _record_import(connection, name, version, digest, accepted, rejected):
    connection.execute(
        """INSERT INTO geographic_reference_imports
        (source_name, source_version, source_sha256, imported_rows, rejected_rows)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (source_name) DO UPDATE SET source_version=EXCLUDED.source_version,
        source_sha256=EXCLUDED.source_sha256, imported_rows=EXCLUDED.imported_rows,
        rejected_rows=EXCLUDED.rejected_rows, imported_at=NOW()""",
        (name, version, digest, accepted, rejected),
    )
