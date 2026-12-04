import asyncio

import pytest

from scout.vacancy_ingestion.extraction_batch_scheduler import BatchSourceScheduler


@pytest.mark.asyncio
async def test_cancel_request_stops_active_sources_and_starts_no_pending_sources():
    state = "running"
    started = asyncio.Event()
    cancelled = asyncio.Event()
    stopping = asyncio.Event()
    extracted = []

    async def extract(source):
        extracted.append(source["id"])
        started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.set()
            raise

    async def request_cancel():
        nonlocal state
        await started.wait()
        state = "cancel_requested"
        stopping.set()

    scheduler = BatchSourceScheduler(1, 1)
    sources = [
        {"id": "active", "adapter_key": "greenhouse"},
        {"id": "pending", "adapter_key": "workday"},
    ]
    await asyncio.gather(
        scheduler.execute(sources, stopping, lambda: state, extract),
        request_cancel(),
    )

    assert cancelled.is_set()
    assert extracted == ["active"]
