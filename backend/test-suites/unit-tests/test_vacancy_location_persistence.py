from datetime import UTC, datetime
from uuid import uuid4

import pytest

from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Cursor:
    def fetchall(self):
        return []

    def fetchone(self):
        return {"inserted": True}


class RecordingConnection:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        return Cursor()


def _vacancy(location):
    return NormalizedVacancy(
        external_job_id="vacancy-1",
        title="Engineer",
        description="Build systems.",
        location_text=location,
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=None,
        source_updated_at=None,
        raw_payload={"location": location},
    )


@pytest.mark.parametrize(
    "location", ["South Africa", "ZA", "ZAF", "Western Cape", None, ""]
)
def test_unresolved_location_is_retained_for_review(location):
    connection = RecordingConnection()
    inserted, updated = VacancyRepository(connection).upsert_batch(
        uuid4(),
        uuid4(),
        "https://example.com/careers",
        [_vacancy(location)],
        cleanup_expired=False,
        now=datetime(2026, 12, 3, tzinfo=UTC),
    )
    query, parameters = connection.calls[1]
    assert (inserted, updated) == (1, 0)
    assert parameters["location_text"] == location
    assert parameters["vacancy_status"] == "needs_review"
    assert parameters["location_resolution_status"] == "unresolved"
    assert "location_resolution_evidence" in query


@pytest.mark.parametrize("location", ["Remote, ZA", "London, United Kingdom"])
def test_remote_and_international_locations_are_not_persisted(location):
    connection = RecordingConnection()
    result = VacancyRepository(connection).upsert_batch(
        uuid4(),
        uuid4(),
        "https://example.com/careers",
        [_vacancy(location)],
        cleanup_expired=False,
        now=datetime(2026, 12, 3, tzinfo=UTC),
    )
    assert result == (0, 0)
    assert len(connection.calls) == 2
    assert "vacancy_location_exclusions" in connection.calls[1][0]
