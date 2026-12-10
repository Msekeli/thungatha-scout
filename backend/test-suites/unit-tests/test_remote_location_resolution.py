import pytest

from scout.geography.location_resolution import LocationReference, resolve_location

REFERENCES = [
    LocationReference(1, "Cape Town", "Western Cape"),
    LocationReference(2, "Stellenbosch", "Western Cape"),
]


@pytest.mark.parametrize(
    "raw",
    ["Remote - Cape Town", "Cape Town, Remote", "Remote role based in Stellenbosch"],
)
def test_remote_role_with_verified_sa_place_is_eligible(raw):
    assert resolve_location(raw, REFERENCES).status == "resolved"


@pytest.mark.parametrize(
    "raw", ["Remote - South Africa", "Remote - Worldwide", "Remote"]
)
def test_unanchored_remote_location_is_excluded(raw):
    assert resolve_location(raw, REFERENCES).status == "excluded_remote"
