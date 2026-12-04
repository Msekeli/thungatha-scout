import asyncio
from functools import lru_cache
from uuid import UUID, uuid4

from psycopg.errors import UniqueViolation

from scout.persistence.database_connection import get_database_connection
from scout.persistence.extraction_batch_repository import ExtractionBatchRepository
from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.settings import Settings, get_settings
from scout.vacancy_ingestion.extraction_batch_commands import (
    cancel_batch,
    pause_batch,
    resume_batch,
)
from scout.vacancy_ingestion.extraction_batch_errors import ActiveExtractionBatchError
from scout.vacancy_ingestion.extraction_batch_start import create_extraction_batch
from scout.vacancy_ingestion.extraction_batch_task_manager import (
    ExtractionBatchTaskManager,
)


class ExtractionBatchService:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._tasks = ExtractionBatchTaskManager(self._settings)

    async def start(self, idempotency_key: str) -> dict:
        if not idempotency_key.strip() or len(idempotency_key) > 200:
            raise ValueError("Idempotency-Key must contain 1 to 200 characters.")
        batch, token, result = await asyncio.to_thread(
            self._create_batch, idempotency_key
        )
        if batch:
            self._tasks.launch(batch, token)
        return result

    def _create_batch(self, idempotency_key: str):
        try:
            with get_database_connection() as connection, connection.transaction():
                repository = ExtractionBatchRepository(connection)
                existing = repository.get_by_key(idempotency_key)
                if existing:
                    return None, None, repository.with_source_progress(existing)
                active = repository.get_current()
                if active and active["state"] != "paused":
                    repository.recover_stale(
                        active["id"], self._settings.extraction_stale_after_seconds
                    )
                batch, token = create_extraction_batch(repository, idempotency_key)
                result = repository.with_source_progress(batch)
        except UniqueViolation:
            with get_database_connection() as connection:
                repository = ExtractionBatchRepository(connection)
                existing = repository.get_by_key(idempotency_key)
                if existing:
                    return None, None, repository.with_source_progress(existing)
                raise ActiveExtractionBatchError(repository.get_current())
        return batch, token, result

    def get(self, batch_id: UUID) -> dict | None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            batch = repository.get(batch_id)
            if batch and batch["state"] != "paused":
                repository.recover_stale(
                    batch_id, self._settings.extraction_stale_after_seconds
                )
                batch = repository.get(batch_id)
            return repository.with_source_progress(batch)

    def current(self) -> dict | None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            batch = repository.get_current()
            if batch and batch["state"] != "paused":
                repository.recover_stale(
                    batch["id"], self._settings.extraction_stale_after_seconds
                )
                batch = repository.get_current()
            return repository.with_source_progress(batch)

    def pause(self, batch_id: UUID) -> dict | None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            return repository.with_source_progress(pause_batch(repository, batch_id))

    async def cancel(self, batch_id: UUID) -> dict | None:
        batch = await asyncio.to_thread(self._persist_cancellation, batch_id)
        if batch and batch["state"] == "cancel_requested":
            self._tasks.stop(batch_id)
        return batch

    def _persist_cancellation(self, batch_id: UUID) -> dict | None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            current = repository.get(batch_id)
            batch = cancel_batch(repository, batch_id)
            if current and current["state"] == "paused" and batch:
                ExtractionRunRepository(connection).delete_incomplete_batch_runs(
                    batch_id
                )
                repository.record_source(batch_id)
                batch = repository.get(batch_id)
            result = repository.with_source_progress(batch)
        return result

    async def resume(self, batch_id: UUID) -> dict | None:
        token = uuid4()
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            current = repository.get(batch_id)
            if current and current["state"] == "running":
                return repository.with_source_progress(current)
            batch, resumed = resume_batch(repository, batch_id, token)
        if batch and resumed:
            self._tasks.launch(batch, token)
        return self.get(batch_id) if batch else None

    async def shutdown(self) -> None:
        await self._tasks.shutdown()


@lru_cache
def get_extraction_batch_service() -> ExtractionBatchService:
    return ExtractionBatchService()
