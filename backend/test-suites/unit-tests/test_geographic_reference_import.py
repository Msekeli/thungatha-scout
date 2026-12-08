import csv

from scout.persistence.geographic_reference_import import (
    eligible_populated_place_rows,
    normalized,
)
from scout.persistence.geographic_alias_import import alias_rows


def test_normalized_name_is_stable():
    assert normalized("  Cape-Town, South Africa ") == "cape town south africa"


def test_import_yields_supported_populated_places_without_review(tmp_path):
    path = tmp_path / "locations.csv"
    fields = ["geoname_id", "name", "feature_code", "review_status", "category"]
    records = [
        ["1", "Cape Town", "PPLA", "", ""],
        ["2", "Pending Town", "PPL", "", ""],
        ["3", "Unclassified", "PPL", "", ""],
        ["4", "Not a place", "ADM1", "approved", "populated_place"],
    ]
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(fields)
        writer.writerows(records)
    assert [row["name"] for row in eligible_populated_place_rows(path)] == [
        "Cape Town",
        "Pending Town",
        "Unclassified",
    ]


def test_alias_import_has_no_manual_approval_fields(tmp_path):
    path = tmp_path / "aliases.csv"
    fields = [
        "geoname_id",
        "alias_name",
        "language_code",
        "review_status",
        "auto_resolvable",
    ]
    records = [
        ["1", "Port Elizabeth", "en"],
        ["1", "Gqeberha", "en"],
    ]
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(fields)
        writer.writerows(records)
    rows = list(alias_rows(path))
    assert [row["alias_name"] for row in rows] == ["Port Elizabeth", "Gqeberha"]
