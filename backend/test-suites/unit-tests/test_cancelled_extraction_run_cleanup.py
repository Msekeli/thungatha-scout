from uuid import uuid4

from scout.persistence.extraction_run_repository import ExtractionRunRepository


class Connection:
    def execute(self, query, parameters):
        self.query, self.parameters = query, parameters


def test_cancelled_source_run_is_deleted_without_touching_vacancies():
    connection = Connection()
    run_id = uuid4()
    ExtractionRunRepository(connection).delete_cancelled(run_id)
    assert "DELETE FROM extraction_runs" in connection.query
    assert "outcome = 'running'" in connection.query
    assert connection.parameters == (run_id,)
    assert "vacancies" not in connection.query
