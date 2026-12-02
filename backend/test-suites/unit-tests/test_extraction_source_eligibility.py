from uuid import uuid4

import pytest

from scout.vacancy_ingestion.extraction_source_eligibility import get_extraction_source
from scout.vacancy_ingestion.source_extraction_errors import (
    SourceNotEligibleError,
    SourceNotFoundError,
)


class FakeSourceRepository:
    def __init__(self, eligible=None, existing=None):
        self.eligible = eligible
        self.existing = existing

    def get_eligible_by_id(self, source_id):
        return self.eligible

    def get_by_id(self, source_id):
        return self.existing


def test_batch_lookup_rejects_source_without_current_approval():
    repository = FakeSourceRepository()
    with pytest.raises(SourceNotEligibleError):
        get_extraction_source(repository, uuid4(), uuid4())


def test_legacy_lookup_does_not_apply_batch_eligibility():
    source = {"id": uuid4()}
    repository = FakeSourceRepository(existing=source)
    assert get_extraction_source(repository, source["id"], None) is source


def test_missing_legacy_source_keeps_not_found_error():
    with pytest.raises(SourceNotFoundError):
        get_extraction_source(FakeSourceRepository(), uuid4(), None)
