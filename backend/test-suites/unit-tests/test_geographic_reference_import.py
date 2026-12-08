import csv

from scout.persistence.geographic_reference_import import (
    eligible_populated_place_rows,
    normalized,
)
from scout.persistence.geographic_alias_import import alias_rows, import_aliases


def test_normalized_name_is_stable():
    assert normalized("  Cape-Town, South Africa ") == "cape town south africa"
    assert normalized("Côte d’Ivoire") == "cote d ivoire"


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


class RecordingConnection:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters):
        self.calls.append((query, parameters))


def test_alias_import_is_idempotent_for_neutral_language_names(tmp_path):
    path = tmp_path / "aliases.csv"
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(
            output, fieldnames=["geoname_id", "alias_name", "language_code"]
        )
        writer.writeheader()
        writer.writerow(
            {"geoname_id": "1", "alias_name": "Port Elizabeth", "language_code": ""}
        )
        writer.writerow(
            {"geoname_id": "2", "alias_name": "Brooklyn", "language_code": "en"}
        )
    connection = RecordingConnection()

    assert import_aliases(connection, path) == (2, 0)
    assert len(connection.calls) == 2
    query, first = connection.calls[0]
    assert "ON CONFLICT (" in query
    assert "COALESCE(language_code, '')" in query
    assert "auto_resolvable=TRUE" in query
    assert first == (1, "Port Elizabeth", "port elizabeth", None)
