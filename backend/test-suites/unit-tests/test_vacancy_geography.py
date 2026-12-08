from scout.vacancies.geography import is_south_african_location


def test_accepts_specific_south_african_populated_place_text() -> None:
    assert is_south_african_location("Cape Town, Western Cape, South Africa")
    assert is_south_african_location("Stellenbosch, South Africa")


def test_country_and_province_labels_are_not_sufficient_location_evidence() -> None:
    assert not is_south_african_location("South Africa")
    assert not is_south_african_location("ZA")
    assert not is_south_african_location("ZAF")
    assert not is_south_african_location("Western Cape")
    assert not is_south_african_location("Gauteng")


def test_remote_and_international_locations_are_not_south_african_places() -> None:
    assert not is_south_african_location("Remote")
    assert not is_south_african_location("Remote, ZA")
    assert not is_south_african_location("London, United Kingdom")


def test_location_matching_uses_word_boundaries() -> None:
    assert not is_south_african_location("New Cape Townish")
