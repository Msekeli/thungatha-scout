from psycopg.connection import Connection

from scout.persistence.vacancy_archive_operations import VacancyArchiveOperations
from scout.persistence.vacancy_insert_only_operations import (
    VacancyInsertOnlyOperations,
)
from scout.persistence.vacancy_ingestion_operations import (
    VacancyIngestionOperations,
)
from scout.persistence.vacancy_read_operations import VacancyReadOperations


class VacancyRepository(
    VacancyIngestionOperations,
    VacancyInsertOnlyOperations,
    VacancyReadOperations,
    VacancyArchiveOperations,
):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection
