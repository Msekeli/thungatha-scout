from uuid import uuid4

from scout.persistence.extraction_batch_repository import ExtractionBatchRepository


def create_extraction_batch(repository: ExtractionBatchRepository, key: str):
    sources = repository.eligible_sources()
    if not sources:
        raise ValueError("No approved employers have verified, permitted sources.")
    batch = repository.create(key, sources)
    token = uuid4()
    repository.set_worker(batch["id"], token)
    return repository.get(batch["id"]), token
