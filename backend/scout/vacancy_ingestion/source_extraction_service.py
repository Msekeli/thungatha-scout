from collections.abc import Callable
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.vacancy_ingestion.source_extraction_execution import (
    execute_source_extraction,
)
from scout.vacancy_ingestion.source_adapter_factories import (
    create_source_adapter_factories,
)
from scout.vacancy_ingestion import source_extraction_history as extraction_history

from scout.vacancies.vacancy_management_service import VacancyManagementService
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapter
from scout.persistence.database_connection import get_database_connection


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
        return await execute_source_extraction(
            self._connection_factory,
            self._adapter_factories,
            source_id,
            batch_id,
            batch_source_id,
        )

    def list_extraction_runs(self, source_id: UUID) -> list[dict[str, Any]]:
        return extraction_history.list_source_runs(self._connection_factory, source_id)

    def list_all_extraction_runs(self) -> list[dict[str, Any]]:
        return extraction_history.list_all_runs(self._connection_factory)
