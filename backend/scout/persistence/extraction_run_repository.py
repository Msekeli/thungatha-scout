from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_run_history_operations import (
    ExtractionRunHistoryOperations,
)
from scout.persistence.extraction_run_finish_operations import (
    ExtractionRunFinishOperations,
)


class ExtractionRunRepository(
    ExtractionRunFinishOperations, ExtractionRunHistoryOperations
):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def create(
        self,
        source_id: UUID,
        batch_id: UUID | None = None,
        batch_source_id: UUID | None = None,
    ) -> UUID:
        tracked_source_id = (batch_source_id or source_id) if batch_id else None
        row = self._connection.execute(
            "INSERT INTO extraction_runs "
            "(source_id, batch_id, batch_source_id, outcome) "
            "VALUES (%s, %s, %s, 'running') RETURNING id",
            (source_id, batch_id, tracked_source_id),
        ).fetchone()
        return row["id"]

