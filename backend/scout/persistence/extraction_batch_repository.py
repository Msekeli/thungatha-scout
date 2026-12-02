from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_batch_create_operations import (
    ExtractionBatchCreateOperations,
)
from scout.persistence.extraction_batch_lifecycle_operations import (
    ExtractionBatchLifecycleOperations,
)
from scout.persistence.extraction_batch_read_operations import (
    ExtractionBatchReadOperations,
)


class ExtractionBatchRepository(
    ExtractionBatchCreateOperations,
    ExtractionBatchLifecycleOperations,
    ExtractionBatchReadOperations,
):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def request_pause(self, batch_id: UUID) -> bool:
        return self.transition(batch_id, ("running",), "pause_requested")

    def resume(self, batch_id: UUID, token: UUID) -> bool:
        return super().resume(batch_id, token)

    def request_cancel(self, batch_id: UUID) -> bool:
        return self.transition(
            batch_id, ("running", "pause_requested", "paused"), "cancel_requested"
        )
