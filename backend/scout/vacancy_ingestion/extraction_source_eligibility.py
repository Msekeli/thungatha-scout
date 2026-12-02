from uuid import UUID

from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.vacancy_ingestion.source_extraction_errors import (
    SourceNotEligibleError,
    SourceNotFoundError,
)


def get_extraction_source(
    repository: EmployerSourceRepository, source_id: UUID, batch_id: UUID | None
) -> dict:
    source = (
        repository.get_eligible_by_id(source_id)
        if batch_id
        else repository.get_by_id(source_id)
    )
    if source is None:
        if batch_id:
            raise SourceNotEligibleError("Batch source is no longer eligible.")
        raise SourceNotFoundError("Employer source not found.")
    return source
