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
