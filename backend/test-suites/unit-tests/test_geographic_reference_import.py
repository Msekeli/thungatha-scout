import csv

from scout.persistence.geographic_reference_import import approved_rows, normalized


def test_normalized_name_is_stable():
    assert normalized("  Cape-Town, South Africa ") == "cape town south africa"


def test_import_only_yields_reviewed_populated_places(tmp_path):
    path = tmp_path / "locations.csv"
    fields = ["geoname_id", "name", "feature_code", "review_status", "category"]
    records = [
        ["1", "Cape Town", "PPLA", "approved", "populated_place"],
        ["2", "Pending Town", "PPL", "pending", "populated_place"],
        ["3", "Unclassified", "PPL", "approved", ""],
        ["4", "Not a place", "ADM1", "approved", "populated_place"],
    ]
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(fields)
        writer.writerows(records)
    assert [row["name"] for row in approved_rows(path)] == ["Cape Town"]


def test_alias_import_requires_approval_and_auto_resolve_is_explicit(tmp_path):
    from scout.persistence.geographic_reference_import import approved_alias_rows

    path = tmp_path / "aliases.csv"
    fields = [
        "geoname_id",
        "alias_name",
        "language_code",
        "review_status",
        "auto_resolvable",
    ]
    records = [
        ["1", "Port Elizabeth", "en", "approved", "true"],
        ["1", "Old Name", "en", "pending", "true"],
    ]
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(fields)
        writer.writerows(records)
    rows = list(approved_alias_rows(path))
    assert [row["alias_name"] for row in rows] == ["Port Elizabeth"]
