from uuid import UUID

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class VacancyDescriptionPersistenceOperations:
    def update_descriptions(
        self, source_id: UUID, vacancies: list[NormalizedVacancy]
    ) -> None:
        for vacancy in vacancies:
            self._connection.execute(
                "UPDATE vacancies SET description = %s, updated_at = NOW() "
                "WHERE source_id = %s AND external_job_id = %s",
                (vacancy.description, source_id, vacancy.external_job_id),
            )
