from collections.abc import Callable
from uuid import UUID

from psycopg.connection import Connection

from scout.vacancy_ingestion.career_page_vacancy_staging_repository import (
    CareerPageVacancyStagingRepository,
)


class CareerPageVacancyBatchStager:
    def __init__(self, factory: Callable[[], Connection], run_id: UUID) -> None:
        self._factory = factory
        self._run_id = run_id
        self.duplicates = False

    async def write(self, vacancies) -> None:
        with self._factory() as connection, connection.transaction():
            inserted = CareerPageVacancyStagingRepository(connection).add_batch(
                self._run_id, vacancies
            )
        self.duplicates = self.duplicates or inserted != len(vacancies)
