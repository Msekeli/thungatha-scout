from datetime import UTC, datetime
from uuid import uuid4

import pytest

from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Cursor:
    def fetchone(self):
        return {"inserted": True}


class RecordingConnection:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        return Cursor()


@pytest.mark.parametrize(
    "location",
    [
        "Cape Town, South Africa",
        "London, United Kingdom",
        "Remote",
        "Unknown",
        "Unclassified",
        "N/A",
        None,
        "",
    ],
)
def test_location_never_blocks_vacancy_upsert(location):
    connection = RecordingConnection()
    vacancy = NormalizedVacancy(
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

    inserted, updated = VacancyRepository(connection).upsert_batch(
        uuid4(),
        uuid4(),
        "https://example.com/careers",
        [vacancy],
        cleanup_expired=False,
        now=datetime(2026, 12, 3, tzinfo=UTC),
    )

    query, parameters = connection.calls[0]
    assert (inserted, updated) == (1, 0)
    assert parameters["location_text"] == location
    assert "DELETE FROM vacancies" not in query
    assert "THEN vacancies.location_text ELSE EXCLUDED.location_text END" in query
    assert query.count("vacancies.location_text") >= 2
