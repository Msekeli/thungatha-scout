from collections.abc import Callable
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.vacancy_repository import VacancyRepository
from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.vacancy_ingestion.adapter_retrieval import retrieve_adapter_result
from scout.vacancy_ingestion.extraction_source_eligibility import get_extraction_source
from scout.vacancy_ingestion.source_extraction_errors import UnsupportedAdapterError
from scout.vacancy_ingestion.source_extraction_run_start import (
    start_source_extraction_run,
)
from scout.vacancy_ingestion.vacancy_ai_pipeline import enrich_adapter_result


async def execute_source_extraction(
    factory: Callable[[], Connection],
    adapter_factories: dict,
    source_id: UUID,
    batch_id: UUID | None,
    batch_source_id: UUID | None,
) -> dict[str, Any]:
    with factory() as connection:
        source = get_extraction_source(
            EmployerSourceRepository(connection), source_id, batch_id
        )
    if source["adapter_key"] == "career_page":
        from scout.vacancy_ingestion.career_page_extraction_service import (
            CareerPageExtractionService,
        )

        service = CareerPageExtractionService(factory, adapter_factories)
        return await service.extract_source(source_id, batch_id, batch_source_id)
    adapter_factory = adapter_factories.get(source["adapter_key"])
    if adapter_factory is None:
        raise UnsupportedAdapterError("No adapter is registered for this source.")
    run_id = start_source_extraction_run(factory, source_id, batch_id, batch_source_id)
    result = await retrieve_adapter_result(adapter_factory(), source["adapter_config"])
    result = enrich_adapter_result(factory, result)
    try:
        with factory() as connection, connection.transaction():
            inserted = updated = 0
            if result.vacancies:
                inserted, updated = VacancyRepository(connection).upsert_batch(
                    source["employer_id"],
                    source_id,
                    source["source_url"],
                    result.vacancies,
                )
            return _finish(connection, run_id, result, inserted, updated)
    except Exception as error:
        with factory() as connection, connection.transaction():
            return ExtractionRunRepository(connection).finish(
                run_id,
                "persistence_failure",
                len(result.vacancies),
                0,
                0,
                False,
                f"Persistence failed ({type(error).__name__}).",
            )


def _finish(connection, run_id, result, inserted, updated):
    return ExtractionRunRepository(connection).finish(
        run_id,
        result.outcome,
        len(result.vacancies),
        inserted,
        updated,
        result.complete,
        result.detail,
    )
