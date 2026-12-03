from scout.persistence.database_connection import get_database_connection
from scout.persistence.extraction_batch_repository import ExtractionBatchRepository


def list_recent_batches(limit: int = 20) -> list[dict]:
    with get_database_connection() as connection, connection.transaction():
        repository = ExtractionBatchRepository(connection)
        return [
            repository.with_source_progress(batch)
            for batch in repository.list_recent(limit)
        ]
