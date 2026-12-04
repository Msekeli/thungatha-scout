import asyncio
from collections.abc import Callable
from dataclasses import replace
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.vacancy_ingestion.source_extraction_finalization import (
    finish_cancelled_source_extraction,
    finish_failed_source_extraction,
    finish_source_extraction,
)
from scout.settings import get_settings
from scout.vacancy_ingestion.recurring_adapter_retrieval import (
    retrieve_recurring_adapter,
)
from scout.vacancy_ingestion.adapter_retrieval import retrieve_adapter_stream
from scout.vacancy_ingestion.source_extraction_lookup import (
    get_source_for_extraction,
)
from scout.vacancy_ingestion.source_extraction_errors import UnsupportedAdapterError
from scout.vacancy_ingestion.source_extraction_run_start import (
    start_source_extraction_run,
)
from scout.vacancy_ingestion.vacancy_chunk_writer import VacancyChunkWriter


async def execute_source_extraction(
    factory: Callable[[], Connection],
    adapter_factories: dict,
    source_id: UUID,
    batch_id: UUID | None,
    batch_source_id: UUID | None,
) -> dict[str, Any]:
    source = await asyncio.to_thread(_load_source, factory, source_id)
    if source["adapter_key"] == "career_page":
        from scout.vacancy_ingestion.career_page_extraction_service import (
            CareerPageExtractionService,
        )

        return await CareerPageExtractionService(
            factory, adapter_factories
        ).extract_source(source_id, batch_id, batch_source_id)
    adapter_factory = adapter_factories.get(source["adapter_key"])
    if adapter_factory is None:
        raise UnsupportedAdapterError("No adapter is registered for this source.")
    run_id = await asyncio.to_thread(
        start_source_extraction_run, factory, source_id, batch_id, batch_source_id
    )
    writer = VacancyChunkWriter(
        factory,
        source,
        source_id,
        run_id,
        get_settings().extraction_persistence_chunk_size,
        insert_only=batch_id is not None,
    )
    try:
        if batch_id is not None:
            result = await retrieve_recurring_adapter(
                adapter_factory, source["adapter_config"], writer.write, get_settings()
            )
        else:
            result = await retrieve_adapter_stream(
                adapter_factory(), source["adapter_config"], writer.write
            )
        if writer.duplicates:
            detail = (
                f"{writer.duplicates} duplicate or invalid vacancy IDs were skipped."
            )
            result = replace(
                result,
                outcome="partial"
                if result.outcome in {"success", "empty"}
                else result.outcome,
                complete=False,
                detail=f"{result.detail} {detail}".strip(),
            )
        with factory() as connection, connection.transaction():
            return finish_source_extraction(connection, run_id, result, writer)
    except asyncio.CancelledError:
        finish_cancelled_source_extraction(factory, run_id, writer)
        raise
    except Exception as error:  # noqa: BLE001
        return finish_failed_source_extraction(factory, run_id, error, writer)


def _load_source(factory, source_id):
    with factory() as connection:
        return get_source_for_extraction(
            EmployerSourceRepository(connection), source_id
        )
