from datetime import UTC, datetime
from uuid import UUID

from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.vacancy_chunk_writer_enrichment import (
    VacancyChunkEnrichmentOperations,
)


class VacancyChunkWriter(VacancyChunkEnrichmentOperations):
    def __init__(self, factory, source, source_id: UUID, run_id: UUID, chunk_size: int):
        if chunk_size < 1:
            raise ValueError("Vacancy persistence chunk size must be positive.")
        self.factory, self.source = factory, source
        self.source_id, self.run_id, self.chunk_size = source_id, run_id, chunk_size
        self.seen_ids: set[str] = set()
        self.initialize_enrichment()
        self.received = self.inserted = self.updated = self.duplicates = 0
        self.unchanged = self.excluded_freshness = 0

    async def write(self, vacancies: list[NormalizedVacancy]) -> None:
        unique = []
        for vacancy in vacancies:
            if (
                not isinstance(vacancy, NormalizedVacancy)
                or not vacancy.external_job_id
            ) or vacancy.external_job_id in self.seen_ids:
                self.duplicates += 1
            else:
                self.seen_ids.add(vacancy.external_job_id)
                unique.append(vacancy)
        for offset in range(0, len(unique), self.chunk_size):
            chunk = unique[offset : offset + self.chunk_size]
            await self._persist(chunk)
            await self._queue_enrichment(chunk)

    async def _persist(self, chunk: list[NormalizedVacancy]) -> None:
        now = datetime.now(UTC)
        freshness_excluded = sum(
            not is_vacancy_fresh(item.published_at, item.source_updated_at, now)
            for item in chunk
        )
        with self.factory() as connection, connection.transaction():
            inserted, updated = VacancyRepository(connection).upsert_batch(
                self.source["employer_id"],
                self.source_id,
                self.source["source_url"],
                chunk,
                cleanup_expired=False,
                now=now,
            )
            self.received += len(chunk)
            self.inserted += inserted
            self.updated += updated
            self.excluded_freshness += freshness_excluded
            self.unchanged += len(chunk) - freshness_excluded - inserted - updated
            ExtractionRunRepository(connection).update_progress(
                self.run_id,
                self.received,
                self.inserted,
                self.updated,
                self.unchanged,
                self.excluded_freshness,
            )

    def cleanup_after_complete_inventory(self) -> None:
        with self.factory() as connection, connection.transaction():
            VacancyRepository(connection).delete_expired_vacancies(self.source_id)
