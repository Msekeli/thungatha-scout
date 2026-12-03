import asyncio
import logging
import traceback
from uuid import UUID

from scout.persistence.database_connection import get_database_connection
from scout.persistence.extraction_batch_repository import ExtractionBatchRepository
from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.settings import Settings, get_settings
from scout.vacancy_ingestion.extraction_batch_scheduler import BatchSourceScheduler
from scout.vacancy_ingestion.extraction_batch_worker_persistence import (
    ExtractionBatchWorkerPersistence,
)
from scout.vacancy_ingestion.extraction_error_diagnostics import safe_exception_detail
from scout.vacancy_ingestion.source_extraction_service import SourceExtractionService

logger = logging.getLogger(__name__)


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
        batch = self._get(batch_id)
        completed = self._completed(batch_id)
        pending = [
            s for s in batch["source_snapshot"] if UUID(s["id"]) not in completed
        ]
        scheduler = BatchSourceScheduler(
            self._settings.extraction_batch_concurrency,
            self._settings.extraction_adapter_concurrency,
        )
        await scheduler.execute(
            pending,
            stopping,
            lambda: self._get(batch_id)["state"],
            lambda source: self._extract(batch_id, source),
        )
        self._finish_boundary(batch_id, stopping.is_set())

    async def _extract(self, batch_id: UUID, source: dict) -> None:
        source_id = UUID(source["id"])
        self._write("set_current_source", batch_id, source_id)
        try:
            await SourceExtractionService().extract_source(source_id, batch_id)
        except Exception as error:  # noqa: BLE001
            detail = safe_exception_detail(error)
            logger.error(
                "Batch source extraction failed: batch_id=%s source_id=%s "
                "adapter_key=%s error=%s\n%s",
                batch_id,
                source_id,
                source.get("adapter_key", "unknown"),
                detail,
                traceback="".join(traceback.format_tb(error.__traceback__)),
            )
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
        self._write("record_source", batch_id)

    async def _heartbeat(self, batch_id: UUID, token: UUID) -> None:
        while True:
            await asyncio.sleep(self._settings.extraction_heartbeat_seconds)
            self._write("heartbeat", batch_id, token)

    def _finish_boundary(self, batch_id: UUID, stopping: bool) -> None:
        batch = self._get(batch_id)
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            incomplete = batch["completed_sources"] < batch["source_count"]
            if stopping and incomplete:
                repository.interrupt(
                    batch_id, "Application shutdown interrupted the run."
                )
            elif batch["state"] == "pause_requested":
                repository.transition(batch_id, ("pause_requested",), "paused")
            elif batch["state"] == "cancel_requested":
                repository.transition(batch_id, ("cancel_requested",), "cancelled")
            elif batch["state"] == "running":
                failures = batch["failed_sources"]
                target = (
                    "succeeded"
                    if failures == 0
                    else ("partial" if batch["successful_sources"] else "failed")
                )
                repository.transition(batch_id, ("running",), target)
