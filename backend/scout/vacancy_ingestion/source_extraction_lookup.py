from uuid import UUID

from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.vacancy_ingestion.source_extraction_errors import SourceNotFoundError


def get_source_for_extraction(
    repository: EmployerSourceRepository, source_id: UUID
) -> dict:
    source = repository.get_by_id(source_id)
    if source is None:
        raise SourceNotFoundError("Employer source not found.")
    return source
