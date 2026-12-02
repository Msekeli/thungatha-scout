import asyncio
import logging
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.vacancy_ai_enrichment import enrich_vacancies

logger = logging.getLogger(__name__)


class VacancyChunkWriter:
    def __init__(self, factory, source, source_id: UUID, run_id: UUID, chunk_size: int):
        if chunk_size < 1:
            raise ValueError("Vacancy persistence chunk size must be positive.")
        self.factory, self.source = factory, source
        self.source_id, self.run_id, self.chunk_size = source_id, run_id, chunk_size
        self.seen_ids: set[str] = set()
        self.received = self.inserted = self.updated = self.duplicates = 0
        self._enrichment_queue = asyncio.Queue(maxsize=2)
        self._enrichment_worker = None

    async def write(self, vacancies: list[NormalizedVacancy]) -> None:
        unique = []
        for vacancy in vacancies:
            if (
                not isinstance(vacancy, NormalizedVacancy)
                or not vacancy.external_job_id
            ):
                self.duplicates += 1
            elif vacancy.external_job_id in self.seen_ids:
                self.duplicates += 1
            else:
                self.seen_ids.add(vacancy.external_job_id)
                unique.append(vacancy)
        for offset in range(0, len(unique), self.chunk_size):
            chunk = unique[offset : offset + self.chunk_size]
            await self._persist(chunk)
            await self._queue_enrichment(chunk)

    async def _persist(self, chunk: list[NormalizedVacancy]) -> None:
        with self.factory() as connection, connection.transaction():
            inserted, updated = VacancyRepository(connection).upsert_batch(
                self.source["employer_id"],
                self.source_id,
                self.source["source_url"],
                chunk,
                cleanup_expired=False,
            )
            self.received += len(chunk)
            self.inserted += inserted
            self.updated += updated
            ExtractionRunRepository(connection).update_progress(
                self.run_id, self.received, self.inserted, self.updated
            )

    async def _queue_enrichment(self, chunk):
        if self._enrichment_worker is None:
            self._enrichment_worker = asyncio.create_task(self._enrich_pending())
        await self._enrichment_queue.put(chunk)

    async def _enrich_pending(self):
        while True:
            chunk = await self._enrichment_queue.get()
            try:
                if chunk is None:
                    return
                await self._enrich(chunk)
            finally:
                self._enrichment_queue.task_done()

    async def _enrich(self, chunk: list[NormalizedVacancy]) -> None:
        try:
            enriched = await asyncio.to_thread(enrich_vacancies, self.factory, chunk)
            changed = [
                item
                for original, item in zip(chunk, enriched)
                if item.description != original.description
            ]
            if changed:
                with self.factory() as connection, connection.transaction():
                    VacancyRepository(connection).update_descriptions(
                        self.source_id, changed
                    )
        except Exception:
            logger.exception("Vacancy enrichment failed; persisted source text remains")

    async def finish(self) -> None:
        if self._enrichment_worker is not None:
            await self._enrichment_queue.join()
            await self._enrichment_queue.put(None)
            await self._enrichment_worker
            self._enrichment_worker = None

    def cleanup_after_complete_inventory(self) -> None:
        with self.factory() as connection, connection.transaction():
            VacancyRepository(connection).delete_expired_vacancies()
