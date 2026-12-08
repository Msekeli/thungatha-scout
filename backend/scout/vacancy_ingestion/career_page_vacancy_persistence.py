from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)


def persist_crawl_vacancies(
    factory: Callable[[], Connection],
    source: dict,
    source_id: UUID,
    run_id: UUID,
    result: CareerPageCrawlResult,
) -> dict[str, Any]:
    complete = result.complete and not result.failed_urls and not result.skipped_urls
    complete = complete and all(
        page.outcome == "success" for page in result.observations
    )
    vacancies = list(result.vacancies)
    outcome = ("success" if vacancies else "empty") if complete else "partial"
    detail = result.detail or ("Crawl was partial." if not complete else None)
    now = datetime.now(UTC)
    freshness_excluded = sum(
        not is_vacancy_fresh(item.published_at, item.source_updated_at, now)
        for item in vacancies
    )
    with factory() as connection, connection.transaction():
        inserted, updated = (0, 0)
        location_excluded = 0
        if vacancies:
            repository = VacancyRepository(connection)
            inserted, updated = repository.upsert_batch(
                source["employer_id"],
                source_id,
                source["source_url"],
                vacancies,
                now=now,
            )
            location_excluded = getattr(repository, "excluded_location", 0)
        return ExtractionRunRepository(connection).finish(
            run_id,
            outcome,
            len(vacancies),
            inserted,
            updated,
            complete,
            detail,
            len(vacancies)
            - freshness_excluded
            - location_excluded
            - inserted
            - updated,
            freshness_excluded,
            diagnostics={"location_excluded": location_excluded},
        )


def finish_crawl_run(
    factory: Callable[[], Connection],
    run_id: UUID,
    outcome: str,
    detail: str,
    complete: bool = False,
) -> dict[str, Any]:
    with factory() as connection, connection.transaction():
        return ExtractionRunRepository(connection).finish(
            run_id, outcome, 0, 0, 0, complete, detail
        )
