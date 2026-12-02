from collections.abc import Callable
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)


def persist_crawl_observations(
    factory: Callable[[], Connection],
    source_id: UUID,
    result: CareerPageCrawlResult,
    sample: list | None = None,
) -> None:
    pages = [
        {
            "requested_url": page.requested_url,
            "final_url": page.final_url,
            "canonical_url": page.canonical_url,
            "status_code": page.status_code,
            "content_type": page.content_type,
            "page_title": page.page_title,
            "platform_key": page.platform_key,
            "observed_at": page.observed_at.isoformat(),
            "outcome": page.outcome,
            "discovered_links": list(page.discovered_links[:20]),
            "vacancies_found": getattr(page, "vacancies_found", 0)
            or len(page.vacancies),
        }
        for page in result.observations
    ]
    vacancy_count = sum(page["vacancies_found"] for page in pages)
    preview = {
        "crawl_complete": result.complete,
        "pages_observed": len(pages),
        "vacancies_found": vacancy_count,
        "total_vacancies": vacancy_count,
        "jobs": [
            {
                "id": item.external_job_id,
                "title": item.title,
                "absolute_url": item.application_url,
                "location": {"name": item.location_text},
            }
            for item in (sample or [])
        ],
        "failed_urls": list(result.failed_urls[:20]),
        "skipped_urls": list(result.skipped_urls[:20]),
        "pages": pages,
    }
    with factory() as connection, connection.transaction():
        EmployerSourceRepository(connection).update_discovery_preview(
            source_id, preview
        )
