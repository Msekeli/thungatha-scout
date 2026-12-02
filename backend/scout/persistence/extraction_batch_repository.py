from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_batch_create_operations import (
    ExtractionBatchCreateOperations,
)
from scout.persistence.extraction_batch_lifecycle_operations import (
    ExtractionBatchLifecycleOperations,
)
from scout.persistence.extraction_batch_progress_operations import (
    ExtractionBatchProgressOperations,
)
from scout.persistence.extraction_batch_read_operations import (
    ExtractionBatchReadOperations,
)
from scout.persistence.extraction_batch_recovery_operations import (
    ExtractionBatchRecoveryOperations,
)


class ExtractionBatchRepository(
    ExtractionBatchCreateOperations,
    ExtractionBatchLifecycleOperations,
    ExtractionBatchProgressOperations,
    ExtractionBatchRecoveryOperations,
    ExtractionBatchReadOperations,
):
    """Compose durable batch lifecycle, progress and recovery operations."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def interrupt(self, batch_id: UUID, detail: str) -> None:
        super().interrupt(batch_id, detail)

    def request_pause(self, batch_id: UUID) -> bool:
        return self.transition(batch_id, ("running",), "pause_requested")

    def resume(self, batch_id: UUID, token: UUID) -> bool:
        return super().resume(batch_id, token)

    def recover_stale(self, batch_id: UUID, seconds: int) -> bool:
        return super().recover_stale(batch_id, seconds)

    def completed_source_ids(self, batch_id: UUID) -> set[UUID]:
        return super().completed_source_ids(batch_id)

    def request_cancel(self, batch_id: UUID) -> bool:
        return self.transition(
            batch_id, ("running", "pause_requested", "paused"), "cancel_requested"
        )
