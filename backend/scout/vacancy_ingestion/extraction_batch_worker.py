import asyncio
from uuid import UUID

from scout.persistence.database_connection import get_database_connection
from scout.persistence.extraction_batch_repository import ExtractionBatchRepository
from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.settings import Settings, get_settings
from scout.vacancy_ingestion.extraction_batch_scheduler import (
    BatchCancellationTimeout,
    BatchSourceScheduler,
)
from scout.vacancy_ingestion.extraction_batch_worker_persistence import (
    ExtractionBatchWorkerPersistence,
)
from scout.vacancy_ingestion.extraction_error_diagnostics import (
    log_batch_source_failure,
)
from scout.vacancy_ingestion.source_extraction_service import SourceExtractionService


class ExtractionBatchWorker(ExtractionBatchWorkerPersistence):
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    async def run(self, batch_id: UUID, token: UUID, stopping: asyncio.Event) -> None:
        heartbeat = asyncio.create_task(self._heartbeat(batch_id, token))
        try:
            await self._execute(batch_id, stopping)
        finally:
            heartbeat.cancel()
            await asyncio.gather(heartbeat, return_exceptions=True)

    async def _execute(self, batch_id: UUID, stopping: asyncio.Event) -> None:
        batch = await asyncio.to_thread(self._get, batch_id)
        completed = await asyncio.to_thread(self._completed, batch_id)
        pending = [
            s for s in batch["source_snapshot"] if UUID(s["id"]) not in completed
        ]
        scheduler = BatchSourceScheduler(
            self._settings.extraction_batch_concurrency,
            self._settings.extraction_adapter_concurrency,
            self._settings.extraction_cancel_grace_seconds,
        )
        try:
            await scheduler.execute(
                pending,
                stopping,
                lambda: self._get_state(batch_id),
                lambda source: self._extract(batch_id, source),
            )
        except BatchCancellationTimeout as error:
            self._finalize_cancellation_timeout(batch_id, str(error))
            return
        except asyncio.CancelledError:
            self._finalize_cancelled(batch_id)
            return
        self._finish_boundary(batch_id, stopping.is_set())

    async def _get_state(self, batch_id: UUID) -> str:
        batch = await asyncio.to_thread(self._get, batch_id)
        return batch["state"]

    def _finalize_cancelled(self, batch_id: UUID) -> None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            batch = repository.get(batch_id)
            if batch and batch["state"] == "cancel_requested":
                ExtractionRunRepository(connection).delete_incomplete_batch_runs(
                    batch_id
                )
                repository.record_source(batch_id)
                repository.transition(batch_id, ("cancel_requested",), "cancelled")

    def _finalize_cancellation_timeout(self, batch_id: UUID, detail: str) -> None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            ExtractionRunRepository(connection).delete_incomplete_batch_runs(batch_id)
            repository.record_source(batch_id)
            repository.interrupt(
                batch_id,
                "Cancellation timed out; active source tasks did not stop cleanly. "
                + detail,
            )

    async def _extract(self, batch_id: UUID, source: dict) -> None:
        source_id = UUID(source["id"])
        await asyncio.to_thread(self._write, "set_current_source", batch_id, source_id)
        try:
            await SourceExtractionService().extract_source(source_id, batch_id)
        except Exception as error:  # noqa: BLE001
            detail = log_batch_source_failure(batch_id, source, error)
            with get_database_connection() as connection, connection.transaction():
                runs = ExtractionRunRepository(connection)
                run_id = runs.create(source_id, batch_id)
                runs.finish(
                    run_id,
                    "transient_failure",
                    0,
                    0,
                    0,
                    False,
                    f"Batch source failed: {detail}",
                )
        await asyncio.to_thread(self._write, "record_source", batch_id)

    async def _heartbeat(self, batch_id: UUID, token: UUID) -> None:
        while True:
            await asyncio.sleep(self._settings.extraction_heartbeat_seconds)
            await asyncio.to_thread(self._write, "heartbeat", batch_id, token)

    def _finish_boundary(self, batch_id: UUID, stopping: bool) -> None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            batch = repository.get(batch_id)
            if batch["state"] == "cancel_requested":
                ExtractionRunRepository(connection).delete_incomplete_batch_runs(
                    batch_id
                )
                repository.record_source(batch_id)
                repository.transition(batch_id, ("cancel_requested",), "cancelled")
            elif stopping and batch["completed_sources"] < batch["source_count"]:
                repository.interrupt(
                    batch_id, "Application shutdown interrupted the run."
                )
            elif batch["state"] == "pause_requested":
                repository.transition(batch_id, ("pause_requested",), "paused")
            elif batch["state"] == "running":
                failures = batch["failed_sources"]
                target = (
                    "succeeded"
                    if failures == 0
                    else ("partial" if batch["successful_sources"] else "failed")
                )
                repository.transition(batch_id, ("running",), target)
