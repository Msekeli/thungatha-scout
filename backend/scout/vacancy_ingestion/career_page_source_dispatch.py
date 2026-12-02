from collections.abc import Callable
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_batch_repository import ExtractionBatchRepository
from scout.vacancy_ingestion.career_page_staged_vacancy_persistence import (
    finish_crawl_run,
)


async def dispatch_existing_source(
    factory: Callable[[], Connection],
    adapter_factories: dict | None,
    source: dict,
    run_id: UUID,
    batch_id: UUID | None,
    batch_source_id: UUID | None,
) -> dict:
    if batch_id:
        with factory() as connection:
            batch = ExtractionBatchRepository(connection).get(batch_id)
        included = any(
            item["id"] == str(source["id"]) for item in batch["source_snapshot"]
        )
        outcome = "success" if included else "blocked"
        detail = (
            "Matched source is included in the batch and will run separately."
            if included
            else "Matched source is outside the eligible batch snapshot."
        )
        finish_crawl_run(factory, run_id, outcome, detail, included)
        return {"outcome": outcome, "complete": included, "detail": detail}
    finish_crawl_run(
        factory,
        run_id,
        "success",
        f"Matched registered {source['adapter_key']} source; delegated extraction.",
        False,
    )
    from scout.vacancy_ingestion.source_extraction_service import (
        SourceExtractionService,
    )

    service = SourceExtractionService(factory, adapter_factories)
    return await service.extract_source(source["id"], batch_id, batch_source_id)
