import asyncio
from dataclasses import replace

from scout.settings import Settings
from scout.vacancy_ingestion.crawling.career_page_ai_extraction import (
    extract_vacancies_with_ai,
)
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageObservation,
)
from scout.vacancy_ingestion.crawling.career_page_observer import observe_page
from scout.vacancy_ingestion.extraction_error_diagnostics import safe_exception_detail


async def observe_with_fallback(context, body, too_large, settings: Settings):
    observation = observe_page(context, body, too_large)
    if observation.vacancies or observation.platform_key:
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
            detail=f"AI fallback unavailable: {safe_exception_detail(error)}",
        )
