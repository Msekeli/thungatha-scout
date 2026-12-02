from functools import lru_cache
from uuid import UUID, uuid4

from psycopg.errors import UniqueViolation

from scout.persistence.database_connection import get_database_connection
from scout.persistence.extraction_batch_repository import ExtractionBatchRepository
from scout.settings import Settings, get_settings
from scout.vacancy_ingestion.extraction_batch_errors import ActiveExtractionBatchError
from scout.vacancy_ingestion.extraction_batch_commands import (
    pause_batch,
    cancel_batch,
    resume_batch,
)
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
        try:
            with get_database_connection() as connection, connection.transaction():
                repository = ExtractionBatchRepository(connection)
                existing = repository.get_by_key(idempotency_key)
                if existing:
                    return existing
                batch = repository.create(
                    idempotency_key, repository.eligible_sources()
                )
                token = uuid4()
                repository.set_worker(batch["id"], token)
                batch = repository.get(batch["id"])
        except UniqueViolation:
            with get_database_connection() as connection:
                repository = ExtractionBatchRepository(connection)
                existing = repository.get_by_key(idempotency_key)
                if existing:
                    return existing
                raise ActiveExtractionBatchError(repository.get_current())
        self._tasks.launch(batch, token)
        return batch

    def get(self, batch_id: UUID) -> dict | None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            batch = repository.get(batch_id)
            if batch and batch["state"] != "paused":
                repository.recover_stale(
                    batch_id, self._settings.extraction_stale_after_seconds
                )
                batch = repository.get(batch_id)
            return batch

    def current(self) -> dict | None:
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            batch = repository.get_current()
            if batch and batch["state"] != "paused":
                repository.recover_stale(
                    batch["id"], self._settings.extraction_stale_after_seconds
                )
                batch = repository.get_current()
            return batch

    def pause(self, batch_id: UUID) -> dict | None:
        with get_database_connection() as connection, connection.transaction():
            return pause_batch(ExtractionBatchRepository(connection), batch_id)

    def cancel(self, batch_id: UUID) -> dict | None:
        with get_database_connection() as connection, connection.transaction():
            return cancel_batch(ExtractionBatchRepository(connection), batch_id)

    async def resume(self, batch_id: UUID) -> dict | None:
        token = uuid4()
        with get_database_connection() as connection, connection.transaction():
            repository = ExtractionBatchRepository(connection)
            current = repository.get(batch_id)
            if current and current["state"] == "running":
                return current
            batch = resume_batch(repository, batch_id, token)
        if batch:
            self._tasks.launch(batch, token)
        return batch

    async def shutdown(self) -> None:
        await self._tasks.shutdown()


@lru_cache
def get_extraction_batch_service() -> ExtractionBatchService:
    return ExtractionBatchService()
