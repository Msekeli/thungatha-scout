import pytest

from scout.geography.location_resolution import LocationReference, resolve_location

REFERENCES = [LocationReference(1, "Cape Town", "Western Cape")]


@pytest.mark.parametrize(
    "raw",
    [
        "London, United Kingdom",
        "Tokyo, Japan",
        "Toronto, CAN",
        "New York, USA",
        "Sydney, AUS",
        "La Paz, Bolivia",
    ],
)
def test_international_country_names_and_codes_are_rejected(raw):
    assert resolve_location(raw, REFERENCES).status == "rejected_international"


@pytest.mark.parametrize("raw", ["ZA", "ZAF", "Cape Town, South Africa"])
def test_south_african_country_name_and_codes_are_not_foreign(raw):
    result = resolve_location(raw, REFERENCES)
    assert result.status != "rejected_international"


def test_ambiguous_region_code_is_not_treated_as_a_country():
    assert resolve_location("San Francisco, CA", REFERENCES).status == "unresolved"


def test_bundled_iso_reference_covers_countries_without_classifying_za_as_foreign():
    from scout.geography.location_resolution_rules import _country_reference

    names, codes = _country_reference()
    assert len(codes) == 248
    assert "united states" in names
    assert "south africa" not in names
    assert "USA" in codes
    assert "ZAF" not in codes
