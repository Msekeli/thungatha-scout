from uuid import UUID

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.vacancy_chunk_persistence import persist_vacancy_chunk
from scout.vacancy_ingestion.vacancy_extraction_quality_diagnostics import (
    VacancyExtractionQualityDiagnostics,
)


class VacancyChunkWriter:
    def __init__(
        self,
        factory,
        source,
        source_id: UUID,
        run_id: UUID,
        chunk_size: int,
        insert_only: bool = False,
    ):
        if chunk_size < 1:
            raise ValueError("Vacancy persistence chunk size must be positive.")
        self.factory, self.source = factory, source
        self.source_id, self.run_id, self.chunk_size = source_id, run_id, chunk_size
        self.insert_only = insert_only
        self.seen_ids: set[str] = set()
        self.received = self.inserted = self.updated = self.duplicates = 0
        self.unchanged = self.excluded_freshness = 0
        self.skipped_existing = self.unknown_dates = self.excluded_location = 0
        self.quality = VacancyExtractionQualityDiagnostics()

    async def write(self, vacancies: list[NormalizedVacancy]) -> None:
        unique = []
        for vacancy in vacancies:
            if (
                not isinstance(vacancy, NormalizedVacancy)
                or not vacancy.external_job_id
                or vacancy.external_job_id in self.seen_ids
            ):
                self.duplicates += 1
            else:
                self.seen_ids.add(vacancy.external_job_id)
                self.quality.record(vacancy)
                unique.append(vacancy)
        for offset in range(0, len(unique), self.chunk_size):
            await self._persist(unique[offset : offset + self.chunk_size])

    def diagnostics(self) -> dict:
        return {
            "adapter_key": self.source.get("adapter_key"),
            "quality": self.quality.snapshot(),
            "persistence": {
                "inserted": self.inserted,
                "skipped_existing": self.skipped_existing,
                "freshness_excluded": self.excluded_freshness,
                "location_excluded": self.excluded_location,
                "unknown_date_inserts": self.unknown_dates,
                "duplicate_or_invalid_ids": self.duplicates,
            },
        }

    async def _persist(self, chunk: list[NormalizedVacancy]) -> None:
        await persist_vacancy_chunk(self, chunk)
