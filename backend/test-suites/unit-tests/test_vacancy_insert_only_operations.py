from datetime import UTC, datetime
from uuid import uuid4

from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Cursor:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class Connection:
    def __init__(self, returned_row):
        self.returned_row = returned_row
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        return Cursor(self.returned_row)


def vacancy(title="Engineer"):
    return NormalizedVacancy(
        external_job_id="job-123",
        title=title,
        description="Description",
        location_text="Cape Town",
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=None,
        source_updated_at=None,
        raw_payload={"id": "job-123", "title": title},
    )


def test_insert_only_persistence_inserts_with_source_url_and_no_update():
    connection = Connection({"id": uuid4()})
    source_url = "https://jobs.example/careers"
    inserted, updated = VacancyRepository(connection).insert_new_batch(
        uuid4(), uuid4(), source_url, [vacancy()], now=datetime.now(UTC)
    )
    query, parameters = connection.calls[0]
    assert (inserted, updated) == (1, 0)
    assert "%(source_url)s" in query
    assert parameters["source_url"] == source_url
    assert "ON CONFLICT (source_id, external_job_id) DO NOTHING" in query
    assert "DO UPDATE" not in query
    assert len(connection.calls) == 1


def test_existing_identity_is_skipped_without_follow_up_mutation():
    connection = Connection(None)
    inserted, updated = VacancyRepository(connection).insert_new_batch(
        uuid4(), uuid4(), "https://jobs.example/careers", [vacancy("Changed title")]
    )
    query, _ = connection.calls[0]
    assert (inserted, updated) == (0, 0)
    assert "DO NOTHING" in query
    assert "UPDATE vacancies" not in query
    assert len(connection.calls) == 1
