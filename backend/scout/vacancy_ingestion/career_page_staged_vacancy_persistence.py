from collections.abc import Callable
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.settings import get_settings
from scout.vacancy_ingestion.career_page_vacancy_staging_repository import (
    CareerPageVacancyStagingRepository,
    normalized_vacancy,
)
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)
from scout.vacancy_ingestion.vacancy_chunk_writer import VacancyChunkWriter


async def persist_staged_crawl(
    factory: Callable[[], Connection],
    source: dict,
    source_id: UUID,
    run_id: UUID,
    result: CareerPageCrawlResult,
) -> dict[str, Any]:
    complete = (
        result.complete
        and not result.failed_urls
        and not result.skipped_urls
        and all(page.outcome == "success" for page in result.observations)
    )
    writer = VacancyChunkWriter(
        factory,
        source,
        source_id,
        run_id,
        get_settings().extraction_persistence_chunk_size,
    )
    after_id = 0
    missing_location = False
    try:
        while True:
            with factory() as connection:
                rows = CareerPageVacancyStagingRepository(connection).read_after(
                    run_id, after_id, writer.chunk_size
                )
            if not rows:
                break
            after_id = rows[-1]["id"]
            vacancies = [normalized_vacancy(row["vacancy_payload"]) for row in rows]
            located = [
                item
                for item in vacancies
                if item.location_text and item.location_text.strip()
            ]
            missing_location = missing_location or len(located) != len(vacancies)
            missing_count = len(vacancies) - len(located)
            writer.received += missing_count
            writer.excluded_location += missing_count
            if located:
                await writer.write(located)
        await writer.finish()
        complete = complete and not missing_location and writer.duplicates == 0
        outcome = ("success" if writer.received else "empty") if complete else "partial"
        detail = result.detail or (
            "Crawl was partial or included vacancies without a location."
            if not complete else None
        )
        return _finish_staged(factory, run_id, outcome, writer, complete, detail)
    except Exception as error:  # noqa: BLE001
        await writer.finish()
        return _finish_staged(
            factory,
            run_id,
            "partial",
            writer,
            False,
            f"Staged vacancy promotion failed ({type(error).__name__}).",
        )


def _finish_staged(factory, run_id, outcome, writer, complete, detail):
    with factory() as connection, connection.transaction():
        CareerPageVacancyStagingRepository(connection).delete_run(run_id)
        return ExtractionRunRepository(connection).finish(
            run_id,
            outcome,
            writer.received,
            writer.inserted,
            writer.updated,
            complete,
            detail,
            writer.unchanged,
            writer.excluded_freshness,
            writer.excluded_location,
        )


def finish_crawl_run(factory, run_id, outcome, detail, complete=False):
    with factory() as connection, connection.transaction():
        CareerPageVacancyStagingRepository(connection).delete_run(run_id)
        return ExtractionRunRepository(connection).finish(
            run_id, outcome, 0, 0, 0, complete, detail
        )
