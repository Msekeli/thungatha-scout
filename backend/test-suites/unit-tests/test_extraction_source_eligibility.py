from uuid import uuid4

import pytest

from scout.vacancy_ingestion.extraction_source_eligibility import (
    get_extraction_source,
)
from scout.vacancy_ingestion.source_extraction_errors import SourceNotFoundError


class Connection:
    def __init__(self, batch):
        self.batch = batch

    def execute(self, query, parameters=None):
        class Cursor:
            def __init__(self, row):
                self.row = row

            def fetchone(self):
                return self.row

        if "employer_sources" in query:
            return Cursor({"id": parameters[0], "adapter_key": "career_page"})
        return Cursor(self.batch)


class Repository:
    def __init__(self, connection):
        self._connection = connection

    def get_by_id(self, source_id):
        return self._connection.execute(
            "SELECT * FROM employer_sources WHERE id = %s", (source_id,)
        ).fetchone()


def test_manual_career_page_extraction_loads_registered_source():
    source_id = uuid4()
    source = get_extraction_source(Repository(Connection(None)), source_id, None)
    assert source["id"] == source_id


def test_batch_career_page_extraction_requires_source_in_snapshot():
    source_id, batch_id = uuid4(), uuid4()
    connection = Connection({"source_snapshot": [{"id": str(uuid4())}]})
    with pytest.raises(SourceNotFoundError):
        get_extraction_source(Repository(connection), source_id, batch_id)


def test_batch_career_page_extraction_accepts_source_in_snapshot():
    source_id, batch_id = uuid4(), uuid4()
    connection = Connection({"source_snapshot": [{"id": str(source_id)}]})
    source = get_extraction_source(Repository(connection), source_id, batch_id)
    assert source["id"] == source_id
