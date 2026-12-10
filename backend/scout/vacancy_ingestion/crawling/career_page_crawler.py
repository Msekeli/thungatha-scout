from collections.abc import Awaitable, Callable
from dataclasses import replace
from crawlee.crawlers import HttpCrawlingContext

from scout.settings import Settings, get_settings
from scout.vacancy_ingestion.crawling.career_page_http_crawler import (
    create_http_crawler,
)
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.crawling.career_page_crawler_handlers import (
    register_failure_handlers,
)
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)
from scout.vacancy_ingestion.crawling.career_page_extraction_strategy import (
    observe_with_fallback,
    run_browser_fallback,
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
        crawler = create_http_crawler(self._settings)

        @crawler.router.default_handler
        async def handle_page(context: HttpCrawlingContext) -> None:
            nonlocal handler_error
            body, too_large = await read_bounded_body(
                context, self._settings.crawler_max_response_bytes
            )
            observation = await observe_with_fallback(
                context, body, too_large, self._settings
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
            result = CareerPageCrawlResult(
                tuple(observations),
                False,
                tuple(failed),
                tuple(skipped),
                f"Crawl interrupted: {detail}",
            )
            if handler_error:
                return result
            return await run_browser_fallback(
                result, safe_start_url, self._settings, on_batch
            )

        complete = bool(observations) and not failed and not skipped
        complete = complete and all(item.outcome == "success" for item in observations)
        result = CareerPageCrawlResult(
            tuple(observations), complete, tuple(failed), tuple(skipped)
        )
        return await run_browser_fallback(
            result, safe_start_url, self._settings, on_batch
        )
