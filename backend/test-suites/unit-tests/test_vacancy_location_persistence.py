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
    "location, expected",
    [
        ("South Africa", "unresolved"),
        ("ZA", "unresolved"),
        ("ZAF", "unresolved"),
        ("Western Cape", "unresolved"),
        (None, "unresolved"),
        ("", "unresolved"),
        ("Brooklyn", "unresolved"),
        ("Remote, ZA", "excluded_remote"),
        ("London, United Kingdom", "rejected_international"),
    ],
)
def test_non_verified_location_is_extracted_then_excluded(location, expected):
    connection = RecordingConnection()
    result = VacancyRepository(connection).upsert_batch(
        uuid4(),
        uuid4(),
        "https://example.com/careers",
        [_vacancy(location)],
        cleanup_expired=False,
        now=datetime(2026, 12, 3, tzinfo=UTC),
    )
    assert result == (1, 0)
    assert len(connection.calls) == 3
    exclusion_query, exclusion_parameters = connection.calls[1]
    assert "vacancy_location_exclusions" in exclusion_query
    assert exclusion_parameters[3] == expected
    vacancy_query, vacancy_parameters = connection.calls[2]
    assert "INSERT INTO vacancies" in vacancy_query
    assert vacancy_parameters["vacancy_status"] == "excluded_location"
    assert vacancy_parameters["location_resolution_status"] == expected
