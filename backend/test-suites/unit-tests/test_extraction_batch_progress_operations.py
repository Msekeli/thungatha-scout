from uuid import uuid4

from scout.persistence.extraction_batch_progress_operations import (
    ExtractionBatchProgressOperations,
)


class Connection:
    def execute(self, query, parameters):
        self.query = query
        self.parameters = parameters


def test_batch_progress_aggregates_explicit_outcome_counters():
    connection = Connection()
    batch_id = uuid4()
    operations = ExtractionBatchProgressOperations()
    operations._connection = connection

    operations.record_source(batch_id)

    for column in ("vacancies_unchanged", "vacancies_excluded_freshness"):
        assert f"{column} =" in connection.query
    assert "completed_sources = (SELECT COUNT(*)" in connection.query
    assert "WHERE outcome <> 'running'" in connection.query
    assert "vacancies_excluded_location" not in connection.query
    assert connection.query.count("%s") == len(connection.parameters)
    assert len(connection.parameters) == 12
    assert set(connection.parameters) == {batch_id}
