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
    def __init__(self, rows, row=None):
        self.rows = rows
        self.row = row
        self.query = ""
        self.parameters = None

    def execute(self, query, parameters=None):
        self.query = query
        self.parameters = parameters
        return Result(rows=self.rows, row=self.row)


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
    assert "vacancies_excluded_location" not in connection.query


def test_batch_read_does_not_expose_legacy_location_counter():
    batch = {"id": uuid4(), "vacancies_excluded_location": 4}
    connection = ProgressConnection([], row=batch)
    repository = ExtractionBatchReadOperations()
    repository._connection = connection

    result = repository.get(batch["id"])

    assert result == {"id": batch["id"]}


def test_missing_batch_has_no_source_progress():
    repository = ExtractionBatchReadOperations()
    assert repository.with_source_progress(None) is None


def test_batch_includes_all_registered_sources_without_review_gates():
    rows = [{"id": uuid4(), "adapter_key": "greenhouse"}]
    connection = ProgressConnection(rows)
    repository = ExtractionBatchReadOperations()
    repository._connection = connection

    assert repository.list_registered_sources() == rows
    assert "e.status" not in connection.query
    assert "s.status" not in connection.query
    assert "permission_status" not in connection.query
    assert "ORDER BY e.name" in connection.query


def test_recent_batches_are_ordered_by_creation_time_and_limited():
    rows = [{"id": uuid4(), "state": "succeeded"}]
    connection = ProgressConnection(rows)
    repository = ExtractionBatchReadOperations()
    repository._connection = connection

    assert repository.list_recent(10) == rows
    assert "ORDER BY created_at DESC LIMIT %s" in connection.query
    assert connection.parameters == (10,)


def test_current_batch_excludes_terminal_history():
    connection = ProgressConnection([], row=None)
    repository = ExtractionBatchReadOperations()
    repository._connection = connection

    assert repository.get_current() is None
    assert "WHERE state IN" in connection.query
    assert "'interrupted'" not in connection.query
    assert "'succeeded'" not in connection.query
    assert "'partial'" not in connection.query
    assert "'failed'" not in connection.query
    assert "'cancelled'" not in connection.query
    assert "'paused'" in connection.query
