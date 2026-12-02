import asyncio

import pytest

from scout.vacancy_ingestion.adapter_retrieval import (
    BatchPersistenceError,
    retrieve_adapter_result,
    retrieve_adapter_stream,
)
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapterResult


class FailingAdapter:
    def __init__(self, error: Exception) -> None:
        self.error = error
        self.closed = False

    async def retrieve(self, source_config):
        raise self.error

    async def close(self) -> None:
        self.closed = True


def test_invalid_adapter_configuration_is_recorded_as_malformed() -> None:
    adapter = FailingAdapter(ValueError("missing slug"))
    result = asyncio.run(retrieve_adapter_result(adapter, {}))
    assert result.outcome == "malformed"
    assert result.complete is False
    assert "missing slug" in result.detail
    assert adapter.closed is True


def test_unexpected_adapter_exception_is_recorded_as_transient_failure() -> None:
    adapter = FailingAdapter(RuntimeError("connection dropped"))
    result = asyncio.run(retrieve_adapter_result(adapter, {}))
    assert result.outcome == "transient_failure"
    assert result.vacancies == []
    assert result.complete is False
    assert "connection dropped" in result.detail
    assert adapter.closed is True


def test_successful_empty_result_is_preserved() -> None:
    class EmptyAdapter:
        async def retrieve(self, source_config):
            return ATSAdapterResult("empty", [], 1, True, total_vacancies=0)

        async def close(self) -> None:
            return None

    result = asyncio.run(retrieve_adapter_result(EmptyAdapter(), {}))
    assert result.outcome == "empty" and result.complete


def test_stream_adapter_emits_batches_and_closes():
    class StreamingAdapter:
        closed = False

        async def retrieve_stream(self, config, emit):
            await emit(["first"])
            await emit(["second"])
            return ATSAdapterResult("success", [], 2, True, total_vacancies=2)

        async def close(self):
            self.closed = True

    adapter, batches = StreamingAdapter(), []

    async def collect(batch):
        batches.extend(batch)

    result = asyncio.run(retrieve_adapter_stream(adapter, {}, collect))
    assert batches == ["first", "second"]
    assert result.vacancies == [] and result.total_vacancies == 2
    assert adapter.closed


def test_stream_persistence_failure_propagates_and_closes():
    class StreamingAdapter:
        closed = False

        async def retrieve_stream(self, config, emit):
            await emit(["vacancy"])
            return ATSAdapterResult("success", [], 1, True)

        async def close(self):
            self.closed = True

    adapter = StreamingAdapter()

    async def fail(_batch):
        raise OSError("database unavailable")

    with pytest.raises(BatchPersistenceError):
        asyncio.run(retrieve_adapter_stream(adapter, {}, fail))
    assert adapter.closed
