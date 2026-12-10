import asyncio
from types import SimpleNamespace

from scout.vacancy_ingestion.crawling import career_page_browser_fallback as browser
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageCrawlResult,
)
from scout.vacancy_ingestion.crawling.career_page_extraction_strategy import (
    run_browser_fallback,
)


def test_browser_fallback_is_opt_in():
    result = CareerPageCrawlResult((), True, (), ())
    settings = SimpleNamespace(crawler_browser_fallback_enabled=False)
    assert (
        asyncio.run(run_browser_fallback(result, "https://example.com", settings))
        is result
    )


def test_browser_fallback_runs_when_http_found_no_vacancies(monkeypatch):
    rendered = CareerPageCrawlResult((), True, (), ())
    calls = []

    async def fake_crawl(url, settings, on_batch):
        calls.append(url)
        return rendered

    monkeypatch.setattr(browser, "crawl_rendered_pages", fake_crawl)
    result = CareerPageCrawlResult((), True, (), ())
    settings = SimpleNamespace(crawler_browser_fallback_enabled=True)
    output = asyncio.run(run_browser_fallback(result, "https://example.com", settings))
    assert calls == ["https://example.com"]
    assert output.complete is True


def test_browser_fallback_skips_when_http_already_found_vacancies():
    page = SimpleNamespace(vacancies=(object(),), vacancies_found=1, platform_key=None)
    result = CareerPageCrawlResult((page,), True, (), ())
    settings = SimpleNamespace(crawler_browser_fallback_enabled=True)
    assert (
        asyncio.run(run_browser_fallback(result, "https://example.com", settings))
        is result
    )


def test_browser_fallback_never_retries_blocked_pages(monkeypatch):
    async def fail(*args, **kwargs):
        raise AssertionError("blocked pages must not be retried")

    monkeypatch.setattr(browser, "crawl_rendered_pages", fail)
    page = SimpleNamespace(
        vacancies=(), vacancies_found=0, platform_key=None, outcome="blocked"
    )
    result = CareerPageCrawlResult((page,), False, (), ())
    settings = SimpleNamespace(crawler_browser_fallback_enabled=True)
    assert (
        asyncio.run(run_browser_fallback(result, "https://example.com", settings))
        is result
    )
