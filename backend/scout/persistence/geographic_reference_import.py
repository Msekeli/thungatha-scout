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


def import_reference(path: Path, version: str) -> tuple[int, int]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    accepted = rejected = 0
    with get_database_connection() as connection, connection.transaction():
        connection.execute("DELETE FROM geographic_locations")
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
                    canonical_name=EXCLUDED.canonical_name,
                    normalized_name=EXCLUDED.normalized_name,
                    province_name=EXCLUDED.province_name,
                    province_code=EXCLUDED.province_code,
                    feature_code=EXCLUDED.feature_code,
                    latitude=EXCLUDED.latitude, longitude=EXCLUDED.longitude,
                    population=EXCLUDED.population, source_version=EXCLUDED.source_version,
                    imported_at=NOW()""",
                    values,
                )
                accepted += 1
            except (KeyError, TypeError, ValueError):
                rejected += 1
        connection.execute(
            """INSERT INTO geographic_reference_imports
            (source_name, source_version, source_sha256, imported_rows, rejected_rows)
            VALUES ('reviewed-location-classification-csv', %s, %s, %s, %s)
            ON CONFLICT (source_name) DO UPDATE SET
            source_version=EXCLUDED.source_version, source_sha256=EXCLUDED.source_sha256,
            imported_rows=EXCLUDED.imported_rows, rejected_rows=EXCLUDED.rejected_rows,
            imported_at=NOW()""",
            (version, digest, accepted, rejected),
        )
    return accepted, rejected
