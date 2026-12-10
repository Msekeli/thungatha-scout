import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace

from test_career_page_crawler import _crawler

from scout.vacancy_ingestion.crawling import career_page_crawler as module
from scout.vacancy_ingestion.crawling import career_page_extraction_strategy
from scout.vacancy_ingestion.crawling.career_page_observation import (
    CareerPageObservation,
)


def test_streaming_callback_releases_vacancies_from_observations(monkeypatch):
    vacancy = SimpleNamespace(external_job_id="job-1")
    observation = CareerPageObservation(
        requested_url="https://example.com/careers",
        final_url="https://example.com/careers",
        canonical_url=None,
        status_code=200,
        content_type="text/html",
        page_title="Careers",
        platform_key=None,
        discovered_links=(),
        vacancies=(vacancy,),
        observed_at=datetime.now(UTC),
        outcome="success",
    )
    monkeypatch.setattr(
        career_page_extraction_strategy, "observe_page", lambda *args: observation
    )
    received = []

    async def on_batch(items):
        received.extend(items)

    result = asyncio.run(
        _crawler(monkeypatch).crawl("https://example.com/careers", on_batch)
    )
    assert received == [vacancy]
    assert result.observations[0].vacancies == ()
    assert result.observations[0].vacancies_found == 1
    assert result.summary()["vacancies_found"] == 1
