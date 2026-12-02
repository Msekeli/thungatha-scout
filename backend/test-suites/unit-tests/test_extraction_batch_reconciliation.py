from datetime import UTC, datetime
from uuid import uuid4

from scout.persistence.extraction_run_repository import ExtractionRunRepository
from test_extraction_run_repository_deltas import FakeConnection, Result


class CancelRequestedBatchConnection(FakeConnection):
    def execute(self, query, parameters=None):
        if "SELECT source_id, started_at" in query:
            return Result(
                {
                    "source_id": uuid4(),
                    "started_at": datetime.now(UTC),
                    "batch_id": uuid4(),
                }
            )
        if "SELECT state FROM extraction_batches" in query:
            return Result({"state": "cancel_requested"})
        result = super().execute(query, parameters)
        if "UPDATE extraction_runs" in query:
            self.finished_parameters = parameters
        return result


def test_cancel_requested_batch_defers_lifecycle_reconciliation():
    connection = CancelRequestedBatchConnection(previous=True, missing=[{}])
    ExtractionRunRepository(connection).finish(uuid4(), "success", 5, 3, 2, True, None)
    assert not connection.missing_query
    assert connection.finished_parameters[7] is False
    assert "reconciliation was deferred" in connection.finished_parameters[8]
