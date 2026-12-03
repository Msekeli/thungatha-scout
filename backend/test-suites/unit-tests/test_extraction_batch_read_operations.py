from uuid import uuid4

from scout.persistence.extraction_batch_read_operations import (
    ExtractionBatchReadOperations,
)


class Result:
    def __init__(self, rows=None, row=None):
        self.rows = rows or []
        self.row = row

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.row


class ProgressConnection:
    def __init__(self, rows):
        self.rows = rows
        self.query = ""
        self.parameters = None

    def execute(self, query, parameters=None):
        self.query = query
        self.parameters = parameters
        return Result(rows=self.rows)


def test_batch_read_includes_per_source_progress():
    batch_id = uuid4()
    rows = [{"source_id": uuid4(), "status": "running"}]
    connection = ProgressConnection(rows)
    repository = ExtractionBatchReadOperations()
    repository._connection = connection

    result = repository.with_source_progress({"id": batch_id, "state": "running"})

    assert result["source_progress"] == rows
    assert connection.parameters == (batch_id, batch_id)
    assert "jsonb_to_recordset" in connection.query
    assert "LEFT JOIN LATERAL" in connection.query
    assert "batch_source_id = source.id" in connection.query


def test_missing_batch_has_no_source_progress():
    repository = ExtractionBatchReadOperations()
    assert repository.with_source_progress(None) is None


def test_eligible_sources_requires_explicit_employer_and_source_approval():
    rows = [{"id": uuid4(), "adapter_key": "greenhouse"}]
    connection = ProgressConnection(rows)
    repository = ExtractionBatchReadOperations()
    repository._connection = connection

    assert repository.eligible_sources() == rows
    assert "e.status = 'approved'" in connection.query
    assert "s.status = 'verified'" in connection.query
    assert "s.permission_status = 'allowed'" in connection.query
    assert "ORDER BY e.name" in connection.query
