from uuid import uuid4

import pytest

from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.vacancy_ingestion.source_extraction_errors import SourceNotFoundError
from scout.vacancy_ingestion.source_extraction_lookup import get_source_for_extraction


class FakeCursor:
    def __init__(self, result):
        self.result = result

    def fetchone(self):
        return self.result


class FakeConnection:
    def __init__(self, result):
        self.result = result
        self.query = None

    def execute(self, query, parameters):
        self.query = (query, parameters)
        return FakeCursor(self.result)


def test_batch_source_lookup_uses_registered_source_without_eligibility_gate():
    source_id = uuid4()
    source = {"id": source_id, "adapter_key": "greenhouse"}
    connection = FakeConnection(source)
    repository = EmployerSourceRepository(connection)

    assert get_source_for_extraction(repository, source_id) is source
    assert "FROM employer_sources" in connection.query[0]
    assert connection.query[1] == (source_id,)


def test_source_lookup_raises_not_found_for_unregistered_source():
    repository = EmployerSourceRepository(FakeConnection(None))

    with pytest.raises(SourceNotFoundError, match="Employer source not found"):
        get_source_for_extraction(repository, uuid4())
