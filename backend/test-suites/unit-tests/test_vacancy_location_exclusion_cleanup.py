from uuid import uuid4

from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Cursor:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class Connection:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        if query.lstrip().startswith("SELECT"):
            return Cursor(
                rows=[
                    {
                        "geoname_id": 1,
                        "canonical_name": "Cape Town",
                        "province_name": "Western Cape",
                        "aliases": [],
                    }
                ]
            )
        if "INSERT INTO vacancies" in query:
            return Cursor(row={"inserted": True})
        return Cursor()


def test_resolved_vacancy_clears_its_previous_location_exclusion():
    connection = Connection()
    vacancy = NormalizedVacancy(
        external_job_id="job-1",
        title="Engineer",
        description="Description",
        location_text="Cape Town",
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=None,
        source_updated_at=None,
        raw_payload={"id": "job-1"},
    )

    VacancyRepository(connection).upsert_batch(
        uuid4(), uuid4(), "https://example.com/careers", [vacancy]
    )

    cleanup = next(
        (query, parameters)
        for query, parameters in connection.calls
        if query.lstrip().startswith("DELETE FROM vacancy_location_exclusions")
    )
    assert cleanup[1][1] == "job-1"
