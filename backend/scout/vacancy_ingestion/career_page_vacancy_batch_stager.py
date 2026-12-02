from collections.abc import Callable
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.vacancy_ingestion.extraction_source_eligibility import get_extraction_source
from scout.vacancy_ingestion.career_page_vacancy_staging_repository import (
    CareerPageVacancyStagingRepository,
)


class CareerPageVacancyBatchStager:
    def __init__(self, factory: Callable[[], Connection], run_id: UUID) -> None:
        self._factory = factory
        self._run_id = run_id
        self.duplicates = False
        self.sample = []

    async def write(self, vacancies) -> None:
        self.sample.extend(vacancies[: 5 - len(self.sample)])
        with self._factory() as connection, connection.transaction():
            inserted = CareerPageVacancyStagingRepository(connection).add_batch(
                self._run_id, vacancies
            )
        self.duplicates = self.duplicates or inserted != len(vacancies)


def start_career_page_run(factory, source_id, batch_id, batch_source_id):
    with factory() as connection:
        repository = EmployerSourceRepository(connection)
        source = get_extraction_source(repository, source_id, batch_id)
        sources = repository.list_for_employer(source["employer_id"])
    with factory() as connection, connection.transaction():
        CareerPageVacancyStagingRepository(connection).delete_expired()
        run_id = ExtractionRunRepository(connection).create(
            source_id, batch_id, batch_source_id
        )
    return source, sources, run_id
