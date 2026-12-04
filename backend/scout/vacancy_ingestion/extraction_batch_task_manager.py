import asyncio
from uuid import UUID

from scout.settings import Settings
from scout.vacancy_ingestion.extraction_batch_worker import ExtractionBatchWorker


class ExtractionBatchTaskManager:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._tasks: dict[UUID, asyncio.Task] = {}
        self._stopping: dict[UUID, asyncio.Event] = {}

    def launch(self, batch: dict, token: UUID) -> None:
        batch_id = batch["id"]
        stopping = asyncio.Event()
        self._stopping[batch_id] = stopping
        task = asyncio.create_task(
            ExtractionBatchWorker(self._settings).run(batch_id, token, stopping)
        )
        self._tasks[batch_id] = task
        task.add_done_callback(lambda done: self._finished(batch_id, done))

    def stop(self, batch_id: UUID) -> None:
        stopping = self._stopping.get(batch_id)
        if stopping:
            stopping.set()
        task = self._tasks.get(batch_id)
        if task and not task.done():
            task.cancel()

    def _finished(self, batch_id: UUID, task: asyncio.Task) -> None:
        self._tasks.pop(batch_id, None)
        self._stopping.pop(batch_id, None)
        if not task.cancelled():
            task.exception()

    async def shutdown(self) -> None:
        tasks = list(self._tasks.items())
        for batch_id, _ in tasks:
            self._interrupt(batch_id, "Application shutdown interrupted the run.")
            self._stopping[batch_id].set()
        if not tasks:
            return
        _, pending = await asyncio.wait(
            [task for _, task in tasks],
            timeout=self._settings.extraction_shutdown_grace_seconds,
        )
        for batch_id, task in tasks:
            if task in pending:
                self._interrupt(batch_id, "Graceful shutdown deadline exceeded.")
                task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

    def _interrupt(self, batch_id: UUID, detail: str) -> None:
        from scout.persistence.database_connection import get_database_connection
        from scout.persistence.extraction_batch_repository import (
            ExtractionBatchRepository,
        )

        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            batch = repository.get(batch_id)
            if batch and batch["completed_sources"] < batch["source_count"]:
                repository.interrupt(batch_id, detail)
