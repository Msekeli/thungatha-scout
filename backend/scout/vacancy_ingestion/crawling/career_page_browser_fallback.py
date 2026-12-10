from datetime import timedelta
from types import SimpleNamespace

from crawlee import ConcurrencySettings
from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext

from scout.settings import Settings
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.crawling.career_page_extraction_strategy import (
    observe_with_fallback,
)
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)
from scout.vacancy_ingestion.crawling.career_page_url_validation import (
    validated_discovered_links,
)

BrowserBatchHandler = callable


async def crawl_rendered_pages(
    start_url: str, settings: Settings, on_batch=None
) -> CareerPageCrawlResult:
    observations, failed, skipped = [], [], []
    crawler = PlaywrightCrawler(
        max_requests_per_crawl=settings.crawler_max_requests_per_run,
        max_crawl_depth=settings.crawler_max_depth,
        max_request_retries=1,
        navigation_timeout=timedelta(
            seconds=settings.crawler_request_timeout_seconds
        ),
        request_handler_timeout=timedelta(
            seconds=settings.crawler_request_timeout_seconds
        ),
        concurrency_settings=ConcurrencySettings(
            max_concurrency=1, desired_concurrency=1
        ),
        respect_robots_txt_file=settings.crawler_respect_robots_txt,
    )

    @crawler.router.default_handler
    async def handle_page(context: PlaywrightCrawlingContext) -> None:
        html = await context.page.content()
        body = html.encode("utf-8")
        too_large = len(body) > settings.crawler_max_response_bytes
        response = context.response
        headers = await response.all_headers() if response else {}
        fake_context = SimpleNamespace(
            request=SimpleNamespace(
                url=context.request.url, loaded_url=context.page.url
            ),
            http_response=SimpleNamespace(
                status_code=response.status if response else 200,
                headers=headers,
            ),
        )
        observation = await observe_with_fallback(
            fake_context, body, too_large, settings
        )
        if on_batch and observation.vacancies:
            await on_batch(list(observation.vacancies))
            observation = observation.__class__(
                **{
                    **observation.__dict__,
                    "vacancies_found": len(observation.vacancies),
                    "vacancies": (),
                }
            )
        observations.append(observation)
        if observation.outcome == "success" and not observation.platform_key:
            links = validated_discovered_links(observation.discovered_links)
            if links:
                await context.add_requests(links)

    @crawler.failed_request_handler
    async def handle_failure(context, error):
        failed.append(context.request.url)

    @crawler.on_skipped_request
    async def handle_skipped(url, reason):
        skipped.append(url)

    await crawler.run([start_url])
    complete = bool(observations) and not failed and not skipped
    complete = complete and all(item.outcome == "success" for item in observations)
    return CareerPageCrawlResult(
        tuple(observations), complete, tuple(failed), tuple(skipped)
    )
