from datetime import UTC, datetime
from uuid import UUID

from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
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
        self.skipped_existing = self.unknown_dates = 0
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
                "unknown_date_inserts": self.unknown_dates,
                "duplicate_or_invalid_ids": self.duplicates,
            },
        }

    async def _persist(self, chunk: list[NormalizedVacancy]) -> None:
        now = datetime.now(UTC)
        with self.factory() as connection, connection.transaction():
            repository = VacancyRepository(connection)
            if self.insert_only:
                result = repository.insert_new_batch(
                    self.source["employer_id"],
                    self.source_id,
                    self.source["source_url"],
                    chunk,
                    now=now,
                )
                inserted, updated = result.inserted, 0
                freshness_excluded, unchanged = (
                    result.excluded_freshness,
                    result.skipped_existing,
                )
                self.skipped_existing += result.skipped_existing
                self.unknown_dates += result.unknown_dates
            else:
                freshness_excluded = sum(
                    not is_vacancy_fresh(item.published_at, item.source_updated_at, now)
                    for item in chunk
                )
                inserted, updated = repository.upsert_batch(
                    self.source["employer_id"],
                    self.source_id,
                    self.source["source_url"],
                    chunk,
                    now=now,
                )
                unchanged = len(chunk) - freshness_excluded - inserted - updated
            self.received += len(chunk)
            self.inserted += inserted
            self.updated += updated
            self.excluded_freshness += freshness_excluded
            self.unchanged += unchanged
            ExtractionRunRepository(connection).update_progress(
                self.run_id,
                self.received,
                self.inserted,
                self.updated,
                self.unchanged,
                self.excluded_freshness,
            )
