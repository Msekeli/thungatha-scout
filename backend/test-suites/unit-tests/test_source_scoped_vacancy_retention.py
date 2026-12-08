from datetime import UTC, datetime, timedelta
from uuid import uuid4

from scout.persistence.vacancy_freshness_policy import FRESHNESS_SQL
from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class FakeCursor:
    def __init__(self, row=None, rowcount=0):
        self._row = row
        self.rowcount = rowcount

    def fetchone(self):
        return self._row

    def fetchall(self):
        return [
            {
                "geoname_id": 1,
                "canonical_name": "Cape Town",
                "province_name": "Western Cape",
                "aliases": [],
            }
        ]


class RecordingConnection:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        if "INSERT INTO vacancies" in query:
            return FakeCursor(row={"inserted": True})
        return FakeCursor(rowcount=1)


def _vacancy(external_id, published_at, source_updated_at):
    return NormalizedVacancy(
        external_job_id=external_id,
        title="Software Engineer",
        description="Build systems.",
        location_text="Cape Town, South Africa",
        department=None,
        office=None,
        application_url=f"https://example.com/jobs/{external_id}",
        published_at=published_at,
        source_updated_at=source_updated_at,
        raw_payload={"id": external_id},
    )


def test_upsert_applies_freshness_admission_without_deleting_existing_rows() -> None:
    now = datetime.now(UTC)
    source_id, employer_id = uuid4(), uuid4()
    connection = RecordingConnection()
    batch = [
        _vacancy("undated", None, None),
        _vacancy("rescued", now - timedelta(days=50), now - timedelta(days=3)),
        _vacancy("expired", now - timedelta(days=50), now - timedelta(days=40)),
    ]
    inserted, updated = VacancyRepository(connection).upsert_batch(
        employer_id, source_id, "https://example.com", batch
    )
    assert (inserted, updated) == (1, 0)
    insert_ids = [
        params["external_job_id"]
        for query, params in connection.calls
        if "INSERT INTO vacancies" in query
    ]
    assert insert_ids == ["undated"]
    assert not any("DELETE FROM vacancies" in query for query, _ in connection.calls)


def test_separate_retention_operation_is_strictly_scoped_to_one_source() -> None:
    source_id = uuid4()
    connection = RecordingConnection()
    deleted = VacancyRepository(connection).delete_expired_vacancies(source_id)
    assert deleted == 1
    query, params = connection.calls[0]
    assert "v.source_id = %s" in query
    assert f"NOT ({FRESHNESS_SQL})" in query
    assert params == (source_id,)
