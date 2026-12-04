from uuid import uuid4

from scout.persistence.extraction_batch_recovery_operations import (
    ExtractionBatchRecoveryOperations,
)


class Result:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class Connection:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters):
        self.calls.append((query, parameters))
        if query.startswith("SELECT state"):
            return Result({"state": "cancel_requested"})
        return Result({"id": parameters[0]})


class Recovery(ExtractionBatchRecoveryOperations):
    def __init__(self, connection):
        self._connection = connection
        self.recorded = False

    def record_source(self, batch_id):
        self.recorded = True


def test_stale_cancellation_discards_running_runs_and_rebuilds_totals():
    connection = Connection()
    recovery = Recovery(connection)
    batch_id = uuid4()

    assert recovery.recover_stale(batch_id, 90) is True

    assert "state = 'cancelled'" in connection.calls[1][0]
    assert "DELETE FROM extraction_runs" in connection.calls[2][0]
    assert "outcome = 'running'" in connection.calls[2][0]
    assert recovery.recorded is True
