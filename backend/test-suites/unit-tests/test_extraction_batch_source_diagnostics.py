from uuid import uuid4

from scout.persistence.extraction_batch_read_operations import (
    ExtractionBatchReadOperations,
)


class Result:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows


class Connection:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, query, parameters):
        self.query, self.parameters = query, parameters
        return Result(self.rows)


def test_source_progress_exposes_diagnostics_and_terminal_source_states():
    batch_id = uuid4()
    diagnostics = {"adapter": {"retry_count": 1}}
    connection = Connection([{"status": "running", "diagnostics": diagnostics}])
    repository = ExtractionBatchReadOperations()
    repository._connection = connection

    result = repository.list_source_progress(batch_id)

    assert result[0]["diagnostics"] == diagnostics
    assert connection.parameters == (batch_id, batch_id)
    assert "batch.state IN ('cancelled', 'interrupted')" in connection.query
    assert "run.diagnostics" in connection.query
    assert "run.outcome = 'empty' AND run.complete" in connection.query
    assert "batch.current_source_id = snapshot.id" in connection.query
    assert "THEN 'partial'" in connection.query
