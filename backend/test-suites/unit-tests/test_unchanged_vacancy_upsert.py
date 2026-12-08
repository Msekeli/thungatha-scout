from uuid import uuid4

from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Cursor:
    rowcount = 0

    def fetchone(self):
        return None

    def fetchall(self):
        return [
            {
                "geoname_id": 1,
                "canonical_name": "Cape Town",
                "province_name": "Western Cape",
                "aliases": [],
            }
        ]


class UnchangedConnection:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        return Cursor()


def test_unchanged_conflict_only_refreshes_seen_metadata():
    connection = UnchangedConnection()
    vacancy = NormalizedVacancy(
        external_job_id="same",
        title="Engineer",
        description="Description",
        location_text="Cape Town, South Africa",
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=None,
        source_updated_at=None,
        raw_payload={"id": "same"},
    )
    source_url = "https://example.com"
    VacancyRepository(connection).upsert_batch(uuid4(), uuid4(), source_url, [vacancy])
    insert = next(
        query for query, _ in connection.calls if "INSERT INTO vacancies" in query
    )
    assert "IS DISTINCT FROM" in insert
    assert "vacancies.location_resolution_status" in insert
    assert "EXCLUDED.location_resolution_status" in insert
    assert "vacancies.resolved_geoname_ids" in insert
    assert "EXCLUDED.resolved_geoname_ids" in insert
    assert "vacancies.location_resolution_evidence" in insert
    assert "EXCLUDED.location_resolution_evidence" in insert
    assert "vacancies.status" in insert
    assert "EXCLUDED.status" in insert
    parameters = next(
        values for query, values in connection.calls if "INSERT INTO vacancies" in query
    )
    assert "%(source_url)s" in insert
    assert parameters["source_url"] == source_url
    assert any(
        "UPDATE vacancies SET raw_payload" in query for query, _ in connection.calls
    )
