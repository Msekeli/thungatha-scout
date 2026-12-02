import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace

from scout.vacancy_ingestion.crawling import career_page_crawler as module
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageObservation,
)


class _Response:
    status_code = 200
    headers = {"content-type": "text/html"}

    async def read_stream(self):
        yield b"<html><title>Careers</title></html>"


class _FakeCrawler:
    scenario = "success"

    def __init__(self, **kwargs):
        self.router = SimpleNamespace(default_handler=self._register)
        self.handler = None
        self.failure_handler = None
        self.skipped_handler = None

    def _register(self, callback):
        self.handler = callback
        return callback

    def failed_request_handler(self, callback):
        self.failure_handler = callback
        return callback

    def on_skipped_request(self, callback):
        self.skipped_handler = callback
        return callback

    async def run(self, urls):
        request = SimpleNamespace(url=urls[0], loaded_url=urls[0])
        context = SimpleNamespace(request=request, http_response=_Response())
        if self.scenario == "timeout":
            raise TimeoutError()
        if self.scenario == "failed":
            await self.failure_handler(context, RuntimeError())
        elif self.scenario == "skipped":
            await self.skipped_handler(request)
        else:
            await self.handler(context)


def _crawler(monkeypatch, scenario="success"):
    _FakeCrawler.scenario = scenario
    monkeypatch.setattr(module, "HttpCrawler", _FakeCrawler)
    monkeypatch.setattr(module, "validate_public_career_url", lambda url: url)
    settings = SimpleNamespace(
        crawler_enabled=True,
        crawler_max_requests_per_run=5,
        crawler_max_depth=2,
        crawler_request_timeout_seconds=10,
        crawler_max_concurrency=1,
        crawler_respect_robots_txt=True,
        crawler_max_response_bytes=1024,
    )
    return module.CareerPageCrawler(settings)


def test_successful_page_is_complete(monkeypatch):
    result = asyncio.run(_crawler(monkeypatch).crawl("https://example.com/careers"))
    assert result.complete is True
    assert len(result.observations) == 1


def test_failed_request_makes_crawl_incomplete(monkeypatch):
    result = asyncio.run(
        _crawler(monkeypatch, "failed").crawl("https://example.com/careers")
    )
    assert result.complete is False
    assert result.failed_urls == ("https://example.com/careers",)


def test_skipped_request_makes_crawl_incomplete(monkeypatch):
    result = asyncio.run(
        _crawler(monkeypatch, "skipped").crawl("https://example.com/careers")
    )
    assert result.complete is False
    assert result.skipped_urls == ("https://example.com/careers",)


def test_timeout_returns_incomplete_result(monkeypatch):
    result = asyncio.run(
        _crawler(monkeypatch, "timeout").crawl("https://example.com/careers")
    )
    assert result.complete is False
    assert result.detail == "Crawl interrupted (TimeoutError)."



def test_streaming_callback_releases_vacancies_from_observations(monkeypatch):
    vacancy = SimpleNamespace(external_job_id="job-1")
    observation = CareerPageObservation(
        requested_url="https://example.com/careers",
        final_url="https://example.com/careers",
        canonical_url=None, status_code=200, content_type="text/html",
        page_title="Careers", platform_key=None, discovered_links=(),
        vacancies=(vacancy,), observed_at=datetime.now(UTC), outcome="success",
    )
    monkeypatch.setattr(module, "observe_page", lambda *args: observation)
    received = []

    async def on_batch(items):
        received.extend(items)

    result = asyncio.run(
        _crawler(monkeypatch).crawl(
            "https://example.com/careers", on_batch=on_batch
        )
    )
    assert received == [vacancy]
    assert result.observations[0].vacancies == ()
    assert result.observations[0].vacancies_found == 1
    assert result.summary()["vacancies_found"] == 1
