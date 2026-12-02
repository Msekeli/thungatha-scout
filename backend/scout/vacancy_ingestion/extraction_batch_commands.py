from uuid import UUID

from scout.persistence.extraction_batch_repository import ExtractionBatchRepository
from scout.vacancy_ingestion.extraction_batch_errors import (
    InvalidExtractionBatchTransition,
)


def pause_batch(repository: ExtractionBatchRepository, batch_id: UUID) -> dict | None:
    batch = repository.get(batch_id)
    if batch is None:
        return None
    if batch["state"] == "running":
        repository.request_pause(batch_id)
    elif batch["state"] not in ("pause_requested", "paused"):
        raise InvalidExtractionBatchTransition(batch["state"])
    return repository.get(batch_id)


def cancel_batch(repository: ExtractionBatchRepository, batch_id: UUID) -> dict | None:
    batch = repository.get(batch_id)
    if batch is None:
        return None
    if batch["state"] == "paused":
        repository.transition(batch_id, ("paused",), "cancelled")
    elif batch["state"] in ("running", "pause_requested"):
        repository.request_cancel(batch_id)
    elif batch["state"] not in ("cancel_requested", "cancelled"):
        raise InvalidExtractionBatchTransition(batch["state"])
    return repository.get(batch_id)


def resume_batch(
    repository: ExtractionBatchRepository, batch_id: UUID, token: UUID
) -> tuple[dict | None, bool]:
    batch = repository.get(batch_id)
    if batch is None:
        return None, False
    if batch["state"] == "running":
        return batch, False
    if batch["state"] != "paused":
        raise InvalidExtractionBatchTransition(batch["state"])
    resumed = repository.resume(batch_id, token)
    return repository.get(batch_id), resumed
