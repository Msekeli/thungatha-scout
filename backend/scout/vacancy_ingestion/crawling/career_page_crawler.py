import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import timedelta

from crawlee import ConcurrencySettings
from crawlee.crawlers import HttpCrawler, HttpCrawlingContext

from scout.settings import Settings, get_settings
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.crawling.career_page_crawler_handlers import (
    register_failure_handlers,
)
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)
from scout.vacancy_ingestion.crawling.career_page_observer import observe_page
from scout.vacancy_ingestion.crawling.career_page_ai_extraction import (
    extract_vacancies_with_ai,
)
from scout.vacancy_ingestion.crawling.career_page_response_reader import (
    read_bounded_body,
)
from scout.vacancy_ingestion.crawling.career_page_url_validation import (
    validate_public_career_url,
    validated_discovered_links,
)
from scout.vacancy_ingestion.extraction_error_diagnostics import safe_exception_detail

VacancyBatchHandler = Callable[[list[NormalizedVacancy]], Awaitable[None]]


class CareerPageCrawler:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    async def crawl(
        self, start_url: str, on_batch: VacancyBatchHandler | None = None
    ) -> CareerPageCrawlResult:
        if not self._settings.crawler_enabled:
            raise RuntimeError("Career-page crawling is disabled.")
        safe_start_url = validate_public_career_url(start_url)
        observations, failed, skipped = [], [], []
        handler_error = None
        crawler = HttpCrawler(
            max_requests_per_crawl=self._settings.crawler_max_requests_per_run,
            max_crawl_depth=self._settings.crawler_max_depth,
            max_request_retries=1,
            navigation_timeout=timedelta(
                seconds=self._settings.crawler_request_timeout_seconds
            ),
            request_handler_timeout=timedelta(
                seconds=self._settings.crawler_request_timeout_seconds
            ),
            concurrency_settings=ConcurrencySettings(
                max_concurrency=self._settings.crawler_max_concurrency,
                desired_concurrency=self._settings.crawler_max_concurrency,
            ),
            respect_robots_txt_file=self._settings.crawler_respect_robots_txt,
            retry_on_blocked=False,
        )

        @crawler.router.default_handler
        async def handle_page(context: HttpCrawlingContext) -> None:
            nonlocal handler_error
            body, too_large = await read_bounded_body(
                context, self._settings.crawler_max_response_bytes
            )
            observation = observe_page(context, body, too_large)
            if not observation.vacancies and not observation.platform_key:
                try:
                    ai_vacancies = await asyncio.to_thread(
                        extract_vacancies_with_ai,
                        body.decode("utf-8", errors="replace"),
                        observation.final_url,
                        self._settings,
                    )
                    if ai_vacancies:
                        observation = replace(
                            observation, vacancies=tuple(ai_vacancies)
                        )
                except Exception as error:  # noqa: BLE001
                    observation = replace(
                        observation,
                        detail=f"AI fallback unavailable: {safe_exception_detail(error)}",
                    )
            if on_batch and observation.vacancies:
                try:
                    await on_batch(list(observation.vacancies))
                except Exception as error:
                    handler_error = error
                    raise
                observation = replace(
                    observation,
                    vacancies_found=len(observation.vacancies),
                    vacancies=(),
                )
            observations.append(observation)
            if observation.outcome == "success" and not observation.platform_key:
                links = validated_discovered_links(observation.discovered_links)
                if links:
                    await context.add_requests(links)

        register_failure_handlers(crawler, failed, skipped)

        try:
            await crawler.run([safe_start_url])
        except Exception as error:  # noqa: BLE001
            detail = safe_exception_detail(handler_error or error)
            return CareerPageCrawlResult(
                tuple(observations),
                False,
                tuple(failed),
                tuple(skipped),
                f"Crawl interrupted: {detail}",
            )

        complete = bool(observations) and not failed and not skipped
        complete = complete and all(item.outcome == "success" for item in observations)
        return CareerPageCrawlResult(
            tuple(observations), complete, tuple(failed), tuple(skipped)
        )
