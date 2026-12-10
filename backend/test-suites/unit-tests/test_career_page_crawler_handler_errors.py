from asyncio import run
from types import SimpleNamespace

from scout.vacancy_ingestion.crawling import career_page_crawler as module
from scout.vacancy_ingestion.crawling import career_page_http_crawler
from scout.vacancy_ingestion.crawling import career_page_extraction_strategy


def test_batch_handler_error_is_preserved(monkeypatch):
    class FakeCrawler:
        def __init__(self, **kwargs):
            self.router = SimpleNamespace(default_handler=self.register)

        def register(self, callback):
            self.handler = callback
            return callback

        def failed_request_handler(self, callback):
            return callback

        def on_skipped_request(self, callback):
            return callback

        async def run(self, urls):
            context = SimpleNamespace(request=SimpleNamespace(url=urls[0]))
            await self.handler(context)

    monkeypatch.setattr(career_page_http_crawler, "HttpCrawler", FakeCrawler)
    monkeypatch.setattr(module, "validate_public_career_url", lambda url: url)
    monkeypatch.setattr(module, "read_bounded_body", _body)
    monkeypatch.setattr(
        career_page_extraction_strategy,
        "observe_page",
        lambda *args: SimpleNamespace(
            vacancies=[object()], outcome="success", platform_key="workday"
        ),
    )

    async def fail_batch(_vacancies):
        raise RuntimeError("staging database unavailable")

    crawler = module.CareerPageCrawler(_settings())
    result = run(crawler.crawl("https://example.com/careers", fail_batch))

    assert result.complete is False
    assert "RuntimeError: staging database unavailable" in result.detail


async def _body(*args):
    return b"", False


def _settings():
    return SimpleNamespace(
        crawler_enabled=True,
        crawler_max_requests_per_run=5,
        crawler_max_depth=2,
        crawler_request_timeout_seconds=10,
        crawler_max_concurrency=1,
        crawler_respect_robots_txt=True,
        crawler_max_response_bytes=1024,
        crawler_browser_fallback_enabled=False,
    )
