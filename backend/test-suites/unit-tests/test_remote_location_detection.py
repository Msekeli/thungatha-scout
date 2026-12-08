from scout.geography.location_resolution import LocationReference, resolve_location

REFERENCES = [LocationReference(1, "Cape Town", "Western Cape")]


def test_remote_working_phrases_are_excluded():
    for raw in (
        "Work remotely in South Africa",
        "Remote anywhere in ZA",
        "Work-from-anywhere",
    ):
        assert resolve_location(raw, REFERENCES).status == "excluded_remote"
