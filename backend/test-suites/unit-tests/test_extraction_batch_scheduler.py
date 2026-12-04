import asyncio

import pytest

from scout.vacancy_ingestion.extraction_batch_scheduler import BatchSourceScheduler


@pytest.mark.parametrize("limit", [3, 5, 6])
def test_scheduler_benchmark_candidates_respect_global_and_adapter_limits(limit):
    async def scenario():
        scheduler = BatchSourceScheduler(concurrency=limit, adapter_limit=1)
        active = maximum = 0
        by_adapter = {}
        adapter_maximum = {}

        async def extract(source):
            nonlocal active, maximum
            adapter = source["adapter_key"]
            active += 1
            by_adapter[adapter] = by_adapter.get(adapter, 0) + 1
            maximum = max(maximum, active)
            adapter_maximum[adapter] = max(
                adapter_maximum.get(adapter, 0), by_adapter[adapter]
            )
            await asyncio.sleep(0.005)
            active -= 1
            by_adapter[adapter] -= 1

        sources = [
            {"id": str(index), "adapter_key": key}
            for index, key in enumerate(("a", "a", "b", "c", "d", "e", "f"))
        ]
        await scheduler.execute(sources, asyncio.Event(), lambda: "running", extract)
        assert maximum == limit
        assert max(adapter_maximum.values()) == 1
        assert len(adapter_maximum) == 6

    asyncio.run(scenario())


def test_scheduler_stops_scheduling_after_pause_request():
    async def scenario():
        scheduler = BatchSourceScheduler(concurrency=2, adapter_limit=1)
        state_calls = 0
        started = []

        def state():
            nonlocal state_calls
            state_calls += 1
            return "running" if state_calls == 1 else "pause_requested"

        async def extract(source):
            started.append(source["id"])
            await asyncio.sleep(0)

        sources = [{"id": str(index), "adapter_key": str(index)} for index in range(5)]
        await scheduler.execute(sources, asyncio.Event(), state, extract)
        assert len(started) == 2
        assert len(sources) == 3

    asyncio.run(scenario())


def test_scheduler_accepts_async_state_reader_and_schedules_sources():
    async def scenario():
        scheduled = []

        async def state():
            return "running"

        async def extract(source):
            scheduled.append(source["id"])

        await BatchSourceScheduler(1, 1).execute(
            [{"id": "first", "adapter_key": "greenhouse"}],
            asyncio.Event(),
            state,
            extract,
        )

        assert scheduled == ["first"]

    asyncio.run(scenario())
