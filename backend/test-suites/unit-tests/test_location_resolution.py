import pytest

from scout.geography.location_resolution import LocationReference, resolve_location

REFERENCES = [
    LocationReference(1, "Cape Town", "Western Cape"),
    LocationReference(2, "Stellenbosch", "Western Cape"),
    LocationReference(3, "Brooklyn", "Gauteng"),
    LocationReference(4, "Brooklyn", "Western Cape"),
]


@pytest.mark.parametrize(
    "raw", ["Cape Town", "Cape Town, South Africa", "Stellenbosch"]
)
def test_resolves_exact_populated_place(raw):
    assert resolve_location(raw, REFERENCES).status == "resolved"


def test_country_and_province_only_are_unresolved():
    for raw in ("South Africa", "ZA", "ZAF", "Western Cape", "Gauteng"):
        assert resolve_location(raw, REFERENCES).status == "unresolved"


def test_remote_is_excluded_even_when_sa_is_mentioned():
    assert (
        resolve_location("Remote - South Africa", REFERENCES).status
        == "excluded_remote"
    )


def test_explicit_province_disambiguates_collision():
    result = resolve_location("Brooklyn, Gauteng", REFERENCES)
    assert result.status == "resolved"
    assert result.geoname_ids == (3,)


def test_ambiguous_name_requires_review():
    assert resolve_location("Brooklyn", REFERENCES).status == "ambiguous"


def test_conflicting_province_does_not_resolve_place():
    result = resolve_location("Cape Town, Gauteng", REFERENCES)
    assert result.status == "unresolved"
    assert result.geoname_ids == ()


def test_international_location_is_rejected():
    assert (
        resolve_location("London, United Kingdom", REFERENCES).status
        == "rejected_international"
    )


def test_missing_location_is_unresolved():
    assert resolve_location(None, REFERENCES).status == "unresolved"


def test_unrelated_text_does_not_match_substrings():
    assert resolve_location("New Cape Townish", REFERENCES).status == "unresolved"
