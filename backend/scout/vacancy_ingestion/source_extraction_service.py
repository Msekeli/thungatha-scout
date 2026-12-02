from collections.abc import Callable
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.vacancy_ingestion.adapter_retrieval import retrieve_adapter_result
from scout.vacancy_ingestion.vacancy_ai_pipeline import enrich_adapter_result
from scout.vacancy_ingestion.source_adapter_factories import (
    create_source_adapter_factories,
)
from scout.vacancy_ingestion.source_extraction_errors import UnsupportedAdapterError
from scout.vacancy_ingestion.extraction_source_eligibility import (
    get_extraction_source,
)
from scout.vacancy_ingestion import source_extraction_history as extraction_history

from scout.vacancies.vacancy_management_service import VacancyManagementService
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapter
from scout.persistence.database_connection import get_database_connection
from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.vacancy_ingestion.source_extraction_run_start import (
    start_source_extraction_run,
)
from scout.persistence.vacancy_repository import VacancyRepository


class SourceExtractionService(VacancyManagementService):
    def __init__(
        self,
        connection_factory: Callable[[], Connection] | None = None,
        adapter_factories: dict[str, Callable[[], ATSAdapter]] | None = None,
    ) -> None:
        factory = connection_factory or get_database_connection
        super().__init__(factory)
        self._connection_factory = factory
        self._adapter_factories = adapter_factories or create_source_adapter_factories()

    async def extract_source(
        self,
        source_id: UUID,
        batch_id: UUID | None = None,
        batch_source_id: UUID | None = None,
    ) -> dict[str, Any]:
        with self._connection_factory() as connection:
            repository = EmployerSourceRepository(connection)
            source = get_extraction_source(repository, source_id, batch_id)
        if source["adapter_key"] == "career_page":
            from scout.vacancy_ingestion.career_page_extraction_service import (
                CareerPageExtractionService,
            )

            return await CareerPageExtractionService(
                self._connection_factory, self._adapter_factories
            ).extract_source(source_id, batch_id, batch_source_id)
        adapter_factory = self._adapter_factories.get(source["adapter_key"])
        if adapter_factory is None:
            raise UnsupportedAdapterError("No adapter is registered for this source.")

        run_id = start_source_extraction_run(
            self._connection_factory, source_id, batch_id, batch_source_id
        )
        result = await retrieve_adapter_result(
            adapter_factory(), source["adapter_config"]
        )
        result = enrich_adapter_result(self._connection_factory, result)
        try:
            with self._connection_factory() as connection, connection.transaction():
                inserted = updated = 0
                if result.vacancies:
                    inserted, updated = VacancyRepository(connection).upsert_batch(
                        source["employer_id"],
                        source_id,
                        source["source_url"],
                        result.vacancies,
                    )
                return ExtractionRunRepository(connection).finish(
                    run_id=run_id,
                    outcome=result.outcome,
                    received=len(result.vacancies),
                    inserted=inserted,
                    updated=updated,
                    complete=result.complete,
                    detail=result.detail,
                )
        except Exception as exception:
            detail = f"Persistence failed ({type(exception).__name__}): {exception}"
            with self._connection_factory() as connection, connection.transaction():
                return ExtractionRunRepository(connection).finish(
                    run_id=run_id,
                    outcome="persistence_failure",
                    received=len(result.vacancies),
                    inserted=0,
                    updated=0,
                    complete=False,
                    detail=detail,
                )

    def list_extraction_runs(self, source_id: UUID) -> list[dict[str, Any]]:
        return extraction_history.list_source_runs(self._connection_factory, source_id)

    def list_all_extraction_runs(self) -> list[dict[str, Any]]:
        return extraction_history.list_all_runs(self._connection_factory)
