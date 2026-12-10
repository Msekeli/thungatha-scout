import asyncio
from types import SimpleNamespace

from scout.vacancy_ingestion.crawling import career_page_extraction_strategy as strategy


def _observation(outcome="success"):
    return SimpleNamespace(
        outcome=outcome,
        vacancies=(),
        platform_key=None,
        final_url="https://example.com/careers",
        detail=None,
    )


def test_ai_fallback_does_not_run_for_blocked_pages(monkeypatch):
    observation = _observation("blocked")

    def fail(*args, **kwargs):
        raise AssertionError("AI must not inspect blocked responses")

    monkeypatch.setattr(strategy, "observe_page", lambda *args: observation)
    monkeypatch.setattr(strategy, "extract_vacancies_with_ai", fail)
    result = asyncio.run(
        strategy.observe_with_fallback(None, b"", False, SimpleNamespace())
    )
    assert result is observation


def test_ai_provider_failure_marks_page_partial(monkeypatch):
    monkeypatch.setattr(strategy, "observe_page", lambda *args: _observation())

    def fail(*args, **kwargs):
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(strategy, "extract_vacancies_with_ai", fail)
    result = asyncio.run(
        strategy.observe_with_fallback(None, b"", False, SimpleNamespace())
    )
    assert result.outcome == "partial"
    assert "provider unavailable" in result.detail
