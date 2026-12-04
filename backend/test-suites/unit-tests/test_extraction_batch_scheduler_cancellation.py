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


@pytest.mark.asyncio
async def test_cancellation_timeout_is_bounded_when_source_ignores_cancel():
    from scout.vacancy_ingestion.extraction_batch_scheduler import (
        BatchCancellationTimeout,
    )

    started = asyncio.Event()
    release = asyncio.Event()

    async def extract(source):
        started.set()
        try:
            await release.wait()
        except asyncio.CancelledError:
            await release.wait()

    scheduler = BatchSourceScheduler(1, 1, cancellation_grace=0.01)
    stopping = asyncio.Event()
    sources = [{"id": "active", "adapter_key": "greenhouse"}]
    run = asyncio.create_task(
        scheduler.execute(sources, stopping, lambda: "running", extract)
    )
    await started.wait()
    stopping.set()

    with pytest.raises(BatchCancellationTimeout):
        await asyncio.wait_for(run, timeout=1.5)

    release.set()
    await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_stop_interrupts_scheduler_while_state_read_is_blocked():
    stopping = asyncio.Event()
    read_started = asyncio.Event()
    scheduled = []

    async def state():
        read_started.set()
        await asyncio.Event().wait()

    async def extract(source):
        scheduled.append(source["id"])

    pending = [{"id": "not-started", "adapter_key": "greenhouse"}]
    run = asyncio.create_task(
        BatchSourceScheduler(1, 1).execute(pending, stopping, state, extract)
    )
    await read_started.wait()
    stopping.set()
    await asyncio.wait_for(run, timeout=0.1)

    assert scheduled == []


