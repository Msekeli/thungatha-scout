from datetime import timedelta

from crawlee import ConcurrencySettings
from crawlee.crawlers import HttpCrawler

from scout.settings import Settings


def create_http_crawler(settings: Settings) -> HttpCrawler:
    return HttpCrawler(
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
            max_concurrency=settings.crawler_max_concurrency,
            desired_concurrency=settings.crawler_max_concurrency,
        ),
        respect_robots_txt_file=settings.crawler_respect_robots_txt,
        retry_on_blocked=False,
    )
