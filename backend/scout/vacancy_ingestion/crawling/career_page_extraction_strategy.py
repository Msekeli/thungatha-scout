import asyncio
from dataclasses import replace

from scout.settings import Settings
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)
from scout.vacancy_ingestion.crawling.career_page_ai_extraction import (
    extract_vacancies_with_ai,
)
from scout.vacancy_ingestion.crawling.career_page_observer import observe_page
from scout.vacancy_ingestion.extraction_error_diagnostics import safe_exception_detail


async def observe_with_fallback(context, body, too_large, settings: Settings):
    observation = observe_page(context, body, too_large)
    if observation.outcome != "success" or observation.vacancies:
        return observation
    if observation.platform_key:
        return observation
    try:
        jobs = await asyncio.to_thread(
            extract_vacancies_with_ai,
            body.decode("utf-8", errors="replace"),
            observation.final_url,
            settings,
        )
        return replace(observation, vacancies=tuple(jobs))
    except Exception as error:  # noqa: BLE001
        return replace(
            observation,
            outcome="partial",
            detail=f"AI fallback unavailable: {safe_exception_detail(error)}",
        )


async def run_browser_fallback(result, start_url, settings, on_batch=None):
    if not settings.crawler_browser_fallback_enabled:
        return result
    if any(page.vacancies or page.vacancies_found for page in result.observations):
        return result
    if any(page.platform_key for page in result.observations):
        return result
    blocked = {
        "blocked",
        "rate_limited",
        "response_too_large",
        "unsupported_content_type",
        "http_failure",
    }
    if result.skipped_urls or any(
        page.outcome in blocked for page in result.observations
    ):
        return result
    try:
        from scout.vacancy_ingestion.crawling.career_page_browser_fallback import (
            crawl_rendered_pages,
        )

        rendered = await crawl_rendered_pages(start_url, settings, on_batch)
        return CareerPageCrawlResult(
            result.observations + rendered.observations,
            result.complete and rendered.complete,
            result.failed_urls + rendered.failed_urls,
            result.skipped_urls + rendered.skipped_urls,
            rendered.detail or result.detail,
        )
    except Exception as error:  # noqa: BLE001
        detail = safe_exception_detail(error)
        return replace(
            result,
            complete=False,
            detail=f"Browser fallback failed: {detail}",
        )
