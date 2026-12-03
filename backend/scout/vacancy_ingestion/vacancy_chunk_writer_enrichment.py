import asyncio
import logging

from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.vacancy_ai_enrichment import enrich_vacancies

logger = logging.getLogger(__name__)


class VacancyChunkEnrichmentOperations:
    def initialize_enrichment(self) -> None:
        self._enrichment_queue = asyncio.Queue(maxsize=2)
        self._enrichment_worker = None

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

