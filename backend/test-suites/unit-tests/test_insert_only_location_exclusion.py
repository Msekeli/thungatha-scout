from uuid import uuid4

from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Cursor:
    def fetchall(self):
        return [
            {
                "geoname_id": 1,
                "canonical_name": "Cape Town",
                "province_name": "Western Cape",
            }
        ]


class Connection:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        return Cursor()


def test_remote_vacancy_is_recorded_as_excluded_but_not_inserted():
    connection = Connection()
    vacancy = NormalizedVacancy(
        external_job_id="remote-1",
        title="Engineer",
        description="Description",
        location_text="Remote - Cape Town",
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=None,
        source_updated_at=None,
        raw_payload={"id": "remote-1"},
    )

    result = VacancyRepository(connection).insert_new_batch(
        uuid4(), uuid4(), "https://example.com/careers", [vacancy]
    )

    assert result.excluded_location == 1
    assert result.inserted == result.skipped_existing == 0
    assert len(connection.calls) == 2
    assert "vacancy_location_exclusions" in connection.calls[1][0]
    assert all("INSERT INTO vacancies" not in query for query, _ in connection.calls)
