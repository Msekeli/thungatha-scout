from datetime import UTC, datetime
from uuid import uuid4

from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Cursor:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row

    def fetchall(self):
        return [
            {
                "geoname_id": 1,
                "canonical_name": "Cape Town",
                "province_name": "Western Cape",
            }
        ]


class Connection:
    def __init__(self, returned_rows):
        self.returned_rows = iter(returned_rows)
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        row = None if query.lstrip().startswith("SELECT") else next(self.returned_rows)
        return Cursor(row)


def vacancy(title="Engineer", published_at=None, source_updated_at=None, location_text="Cape Town"):
    return NormalizedVacancy(
        external_job_id="job-123",
        title=title,
        description="Description",
        location_text=location_text,
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=published_at,
        source_updated_at=source_updated_at,
        raw_payload={"id": "job-123", "title": title},
    )


def test_insert_only_persistence_reports_insert_and_source_url():
    connection = Connection([{"id": uuid4()}])
    source_url = "https://jobs.example/careers"
    result = VacancyRepository(connection).insert_new_batch(
        uuid4(), uuid4(), source_url, [vacancy()], now=datetime.now(UTC)
    )
    query, parameters = connection.calls[1]
    assert result.inserted == 1
    assert result.skipped_existing == result.excluded_freshness == 0
    assert result.unknown_dates == 1
    assert result.excluded_location == 0
    assert parameters["vacancy_status"] == "active"
    assert "%(source_url)s" in query
    assert parameters["source_url"] == source_url
    assert "ON CONFLICT (source_id, external_job_id) DO NOTHING" in query
    assert "DO UPDATE" not in query


def test_existing_identity_is_counted_without_follow_up_mutation():
    connection = Connection([None])
    result = VacancyRepository(connection).insert_new_batch(
        uuid4(), uuid4(), "https://jobs.example/careers", [vacancy("Changed title")]
    )
    query, _ = connection.calls[1]
    assert result.inserted == 0
    assert result.skipped_existing == 1
    assert result.excluded_freshness == result.unknown_dates == 0
    assert "UPDATE vacancies" not in query
    assert len(connection.calls) == 2
    assert connection.calls[0][0].lstrip().startswith("SELECT")
    assert connection.calls[1][0].lstrip().startswith("INSERT INTO vacancies")


def test_stale_vacancy_is_rejected_before_database_write():
    connection = Connection([])
    now = datetime(2026, 12, 4, tzinfo=UTC)
    result = VacancyRepository(connection).insert_new_batch(
        uuid4(),
        uuid4(),
        "https://jobs.example/careers",
        [vacancy(published_at="2026-10-29T00:00:00+00:00")],
        now=now,
    )
    assert result.excluded_freshness == 1
    assert result.inserted == result.skipped_existing == result.unknown_dates == 0
    assert len(connection.calls) == 0



def test_excluded_location_is_recorded_without_inserting_vacancy():
    connection = Connection([None])
    result = VacancyRepository(connection).insert_new_batch(
        uuid4(),
        uuid4(),
        "https://jobs.example/careers",
        [vacancy(location_text="Remote - Cape Town")],
        now=datetime.now(UTC),
    )
    assert result.excluded_location == 1
    assert result.inserted == result.skipped_existing == 0
    assert len(connection.calls) == 2
    assert "vacancy_location_exclusions" in connection.calls[1][0]
    assert all("INSERT INTO vacancies" not in query for query, _ in connection.calls)
