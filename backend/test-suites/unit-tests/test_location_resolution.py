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


@pytest.mark.parametrize(
    "raw",
    ["Remote - Cape Town", "Cape Town, Remote", "Remote role based in Stellenbosch"],
)
def test_remote_role_with_verified_sa_place_is_eligible(raw):
    assert resolve_location(raw, REFERENCES).status == "resolved"


def test_remote_country_only_remains_excluded():
    assert (
        resolve_location("Remote - South Africa", REFERENCES).status
        == "excluded_remote"
    )


def test_explicit_province_disambiguates_collision():
    result = resolve_location("Brooklyn, Gauteng", REFERENCES)
    assert result.status == "resolved"
    assert result.geoname_ids == (3,)


def test_name_collision_remains_ambiguous_without_province():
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


def test_multi_location_resolves_each_segment_and_preserves_evidence():
    result = resolve_location("Cape Town | London, United Kingdom | Remote", REFERENCES)
    assert result.status == "resolved"
    assert result.geoname_ids == (1,)
    assert [part.status for part in result.components] == [
        "resolved",
        "rejected_international",
        "excluded_remote",
    ]


def test_multiple_verified_south_african_places_are_preserved():
    result = resolve_location("Cape Town; Stellenbosch", REFERENCES)
    assert result.status == "resolved"
    assert result.geoname_ids == (1, 2)
    assert len(result.components) == 2


def test_remote_only_location_remains_excluded():
    assert (
        resolve_location("Remote | Work from anywhere", REFERENCES).status
        == "excluded_remote"
    )


def test_exact_alias_resolves_with_alias_evidence():
    references = [LocationReference(5, "Gqeberha", "Eastern Cape", ("port elizabeth",))]
    result = resolve_location("Port Elizabeth", references)
    assert result.status == "resolved"
    assert result.geoname_ids == (5,)
    assert result.evidence == ("exact_alias",)
