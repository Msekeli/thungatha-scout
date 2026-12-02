from uuid import uuid4

import pytest

from scout.vacancy_ingestion.extraction_batch_commands import (
    cancel_batch,
    pause_batch,
    resume_batch,
)
from scout.vacancy_ingestion.extraction_batch_errors import (
    InvalidExtractionBatchTransition,
)

from scout.vacancy_ingestion.extraction_batch_errors import (
    InvalidExtractionBatchTransition,
)

    cancel_batch,
    pause_batch,
    resume_batch,
)
from scout.vacancy_ingestion.extraction_batch_errors import (
    InvalidExtractionBatchTransition,
)
from uuid import uuid4


class FakeRepository:
    def __init__(self, state):
        self.batch = {"id": uuid4(), "state": state}
        self.actions = []

    def get(self, batch_id):
        return self.batch

    def request_pause(self, batch_id):
        self.actions.append("pause")
        self.batch["state"] = "pause_requested"

    def request_cancel(self, batch_id):
        self.actions.append("cancel")
        self.batch["state"] = "cancel_requested"

    def transition(self, batch_id, allowed, target):
        self.actions.append(target)
        self.batch["state"] = target

    def resume(self, batch_id, token):
        self.actions.append("resume")
        self.batch["state"] = "running"
        return True


def test_pause_is_idempotent_after_request():
    repository = FakeRepository("pause_requested")
    pause_batch(repository, repository.batch["id"])
    assert repository.actions == []


def test_pause_rejects_terminal_state():
    repository = FakeRepository("succeeded")
    with pytest.raises(InvalidExtractionBatchTransition):
        pause_batch(repository, repository.batch["id"])


def test_cancel_from_paused_is_immediate():
    repository = FakeRepository("paused")
    cancel_batch(repository, repository.batch["id"])
    assert repository.batch["state"] == "cancelled"


def test_resume_only_restarts_paused_batch():
    repository = FakeRepository("paused")
    resume_batch(repository, repository.batch["id"], uuid4())
    assert repository.batch["state"] == "running"
    _, resumed = resume_batch(repository, repository.batch["id"], uuid4())
    assert resumed is False
    assert repository.actions == ["resume"]
