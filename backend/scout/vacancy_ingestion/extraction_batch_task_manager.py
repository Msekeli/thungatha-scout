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

    def _finished(self, batch_id: UUID, task: asyncio.Task) -> None:
        self._tasks.pop(batch_id, None)
        self._stopping.pop(batch_id, None)
        if not task.cancelled():
            task.exception()

    async def shutdown(self) -> None:
        for event in self._stopping.values():
            event.set()
        tasks = list(self._tasks.items())
        if not tasks:
            return
        _, pending = await asyncio.wait(
            [task for _, task in tasks],
            timeout=self._settings.extraction_shutdown_grace_seconds,
        )
        for batch_id, task in tasks:
            if task in pending:
                self._interrupt(batch_id)
                task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

    def _interrupt(self, batch_id: UUID) -> None:
        from scout.persistence.database_connection import get_database_connection
        from scout.persistence.extraction_batch_repository import (
            ExtractionBatchRepository,
        )

        with get_database_connection() as connection, connection.transaction():
            ExtractionBatchRepository(connection).interrupt(
                batch_id, "Graceful shutdown deadline exceeded."
            )
