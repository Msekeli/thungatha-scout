from uuid import UUID

from scout.persistence.extraction_batch_repository import ExtractionBatchRepository
from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.vacancy_ingestion.source_extraction_errors import SourceNotFoundError
from scout.vacancy_ingestion.source_extraction_lookup import get_source_for_extraction


def get_extraction_source(
    repository: EmployerSourceRepository, source_id: UUID, batch_id: UUID | None
) -> dict:
    source = get_source_for_extraction(repository, source_id)
    if batch_id is None:
        return source
    batch = ExtractionBatchRepository(repository._connection).get(batch_id)
    included = batch and any(
        UUID(item["id"]) == source_id for item in batch["source_snapshot"]
    )
    if not included:
        raise SourceNotFoundError("Recruitment source is not included in this batch.")
    return source
