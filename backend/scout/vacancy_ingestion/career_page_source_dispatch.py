from collections.abc import Callable
from uuid import UUID

from psycopg.connection import Connection

from scout.vacancy_ingestion.career_page_vacancy_persistence import finish_crawl_run


async def dispatch_existing_source(
    factory: Callable[[], Connection],
    adapter_factories: dict | None,
    source: dict,
    run_id: UUID,
    batch_id: UUID | None,
    batch_source_id: UUID | None,
) -> dict:
    finish_crawl_run(
        factory,
        run_id,
        "success",
        f"Matched registered {source['adapter_key']} source; delegated extraction.",
        True,
    )
    from scout.vacancy_ingestion.source_extraction_service import (
        SourceExtractionService,
    )

    service = SourceExtractionService(factory, adapter_factories)
    return await service.extract_source(source["id"], batch_id, batch_source_id)
