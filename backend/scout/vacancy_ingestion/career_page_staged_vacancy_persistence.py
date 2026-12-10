from collections.abc import Callable
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.vacancy_ingestion.career_page_staged_vacancy_finalization import (
    finish_crawl_run,
    finish_staged_crawl,
)
from scout.vacancy_ingestion.career_page_vacancy_staging_repository import (
    CareerPageVacancyStagingRepository,
    normalized_vacancy,
)
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)
from scout.vacancy_ingestion.extraction_error_diagnostics import (
    safe_exception_detail,
)
from scout.vacancy_ingestion.source_extraction_pipeline import create_vacancy_writer

__all__ = ["finish_crawl_run", "persist_staged_crawl"]


def _crawl_diagnostics(result):
    return {
        "pages_observed": len(result.observations),
        "vacancies_found": sum(
            page.vacancies_found or len(page.vacancies) for page in result.observations
        ),
        "failed_request_count": len(result.failed_urls),
        "skipped_request_count": len(result.skipped_urls),
        "page_outcomes": [
            {
                "status_code": page.status_code,
                "content_type": page.content_type,
                "platform_key": page.platform_key,
                "page_title": page.page_title,
                "outcome": page.outcome,
                "detail": page.detail,
                "vacancies_found": page.vacancies_found or len(page.vacancies),
            }
            for page in result.observations
        ],
    }


async def persist_staged_crawl(
    factory: Callable[[], Connection],
    source: dict,
    source_id: UUID,
    run_id: UUID,
    result: CareerPageCrawlResult,
    batch_id: UUID | None = None,
) -> dict[str, Any]:
    complete = (
        result.complete
        and not result.failed_urls
        and not result.skipped_urls
        and all(page.outcome == "success" for page in result.observations)
    )
    writer = create_vacancy_writer(factory, source, source_id, run_id, batch_id)
    after_id = 0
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
            await writer.write(vacancies)
        complete = complete and writer.duplicates == 0
        outcome = ("success" if writer.received else "empty") if complete else "partial"
        detail = result.detail or ("Crawl was partial." if not complete else None)
        return finish_staged_crawl(
            factory,
            run_id,
            outcome,
            writer,
            complete,
            detail,
            {"crawl": _crawl_diagnostics(result)},
        )
    except Exception as error:  # noqa: BLE001
        return finish_staged_crawl(
            factory,
            run_id,
            "partial",
            writer,
            False,
            f"Staged vacancy promotion failed: {safe_exception_detail(error)}",
        )
