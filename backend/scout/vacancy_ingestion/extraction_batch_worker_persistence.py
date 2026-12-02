from uuid import UUID

from scout.persistence.database_connection import get_database_connection
from scout.persistence.extraction_batch_repository import ExtractionBatchRepository


class ExtractionBatchWorkerPersistence:
    def _get(self, batch_id: UUID) -> dict:
        with get_database_connection() as connection:
            return ExtractionBatchRepository(connection).get(batch_id)

    def _completed(self, batch_id: UUID) -> set[UUID]:
        with get_database_connection() as connection:
            return ExtractionBatchRepository(connection).completed_source_ids(batch_id)

    def _write(self, method: str, *args) -> None:
        with get_database_connection() as connection, connection.transaction():
            getattr(ExtractionBatchRepository(connection), method)(*args)
