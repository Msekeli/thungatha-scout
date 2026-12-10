import pytest

from scout.geography.location_resolution import LocationReference, resolve_location

REFERENCES = [
    LocationReference(1, "Cape Town", "Western Cape"),
    LocationReference(2, "Stellenbosch", "Western Cape"),
]


@pytest.mark.parametrize(
    "raw",
    [
        "Remote - Cape Town",
        "Cape Town, Remote",
        "Remote role based in Stellenbosch",
        "Remote - South Africa",
        "Remote - Worldwide",
        "Remote",
    ],
)
def test_all_remote_vacancies_are_excluded(raw):
    assert resolve_location(raw, REFERENCES).status == "excluded_remote"


def test_remote_component_excludes_listing_even_with_sa_office_location():
    result = resolve_location("Cape Town | Remote", REFERENCES)
    assert result.status == "excluded_remote"
    assert result.geoname_ids == (1,)
    assert [part.status for part in result.components] == [
        "resolved",
        "excluded_remote",
    ]
