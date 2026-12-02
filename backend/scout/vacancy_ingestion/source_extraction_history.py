from collections.abc import Callable
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.vacancy_ingestion.source_extraction_errors import SourceNotFoundError


def list_source_runs(
    factory: Callable[[], Connection], source_id: UUID
) -> list[dict[str, Any]]:
    with factory() as connection:
        if EmployerSourceRepository(connection).get_by_id(source_id) is None:
            raise SourceNotFoundError("Employer source not found.")
        return ExtractionRunRepository(connection).list_for_source(source_id)


def list_all_runs(factory: Callable[[], Connection]) -> list[dict[str, Any]]:
    with factory() as connection:
        return ExtractionRunRepository(connection).list_latest_for_all_sources()
