import asyncio
from types import SimpleNamespace
from uuid import uuid4

from scout.vacancy_ingestion.extraction_batch_task_manager import (
    ExtractionBatchTaskManager,
)


def test_stop_signals_worker_without_cancelling_it():
    async def scenario():
        batch_id = uuid4()
        manager = ExtractionBatchTaskManager(SimpleNamespace())
        stopping = asyncio.Event()
        finished = asyncio.Event()

        async def worker():
            await stopping.wait()
            finished.set()

        task = asyncio.create_task(worker())
        manager._tasks[batch_id] = task
        manager._stopping[batch_id] = stopping
        manager.stop(batch_id)
        await asyncio.wait_for(finished.wait(), timeout=0.1)
        await task

        assert not task.cancelled()

    asyncio.run(scenario())
