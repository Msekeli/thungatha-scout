import asyncio
from types import SimpleNamespace

import pytest

from scout.vacancy_ingestion import recurring_adapter_retrieval as retrieval
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapterResult


async def _no_wait(_delay):
    return None


@pytest.mark.asyncio
async def test_transient_recurring_failure_is_retried(monkeypatch):
    calls = 0

    async def fake_retrieve(adapter, config, on_batch):
        nonlocal calls
        calls += 1
        outcome = "transient_failure" if calls == 1 else "success"
        return ATSAdapterResult(outcome, [], 1, outcome == "success")

    monkeypatch.setattr(retrieval, "retrieve_adapter_stream", fake_retrieve)
    settings = SimpleNamespace(
        extraction_retry_attempts=1,
        extraction_request_timeout_seconds=2,
        extraction_retry_backoff_seconds=0.1,
    )
    result = await retrieval.retrieve_recurring_adapter(
        object, {}, lambda _: None, settings
    )

    assert result.outcome == "success"
    assert calls == 2


@pytest.mark.asyncio
async def test_recurring_retries_are_bounded(monkeypatch):
    calls = 0

    async def fake_retrieve(adapter, config, on_batch):
        nonlocal calls
        calls += 1
        return ATSAdapterResult("rate_limited", [], 0, False)

    monkeypatch.setattr(retrieval, "retrieve_adapter_stream", fake_retrieve)
    settings = SimpleNamespace(
        extraction_retry_attempts=1,
        extraction_request_timeout_seconds=2,
        extraction_retry_backoff_seconds=0.1,
    )
    result = await retrieval.retrieve_recurring_adapter(
        object, {}, lambda _: None, settings
    )

    assert result.outcome == "rate_limited"
    assert calls == 2


@pytest.mark.asyncio
async def test_timeout_is_retried_and_a_fresh_adapter_is_created(monkeypatch):
    calls = 0
    adapters = []

    def factory():
        adapter = object()
        adapters.append(adapter)
        return adapter

    async def fake_retrieve(adapter, config, on_batch):
        nonlocal calls
        calls += 1
        if calls == 1:
            await asyncio.sleep(1)
        return ATSAdapterResult("success", [], 0, True)

    monkeypatch.setattr(retrieval, "retrieve_adapter_stream", fake_retrieve)
    monkeypatch.setattr(retrieval.asyncio, "sleep", _no_wait)
    settings = SimpleNamespace(
        extraction_retry_attempts=1,
        extraction_request_timeout_seconds=0.01,
        extraction_retry_backoff_seconds=0.1,
    )
    result = await retrieval.retrieve_recurring_adapter(
        factory, {}, lambda _: None, settings
    )

    assert result.outcome == "success"
    assert calls == 2
    assert len(adapters) == 2 and adapters[0] is not adapters[1]


@pytest.mark.asyncio
async def test_timeout_exhaustion_returns_transient_failure(monkeypatch):
    calls = 0

    async def fake_retrieve(adapter, config, on_batch):
        nonlocal calls
        calls += 1
        await asyncio.sleep(1)

    async def no_wait(_delay):
        return None

    monkeypatch.setattr(retrieval, "retrieve_adapter_stream", fake_retrieve)
    monkeypatch.setattr(retrieval.asyncio, "sleep", no_wait)
    settings = SimpleNamespace(
        extraction_retry_attempts=1,
        extraction_request_timeout_seconds=0.01,
        extraction_retry_backoff_seconds=0.1,
    )
    result = await retrieval.retrieve_recurring_adapter(
        object, {}, lambda _: None, settings
    )

    assert result.outcome == "transient_failure"
    assert result.complete is False
    assert calls == 2
