import asyncio
import logging
from collections.abc import Callable
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.persistence.vacancy_repository import VacancyRepository
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.vacancy_ai_enrichment import enrich_vacancies

logger = logging.getLogger(__name__)


async def persist_vacancy_chunks(
    factory: Callable[[], Connection],
    source: dict,
    source_id: UUID,
    run_id: UUID,
    vacancies: list[NormalizedVacancy],
    chunk_size: int,
) -> tuple[int, int, int]:
    received = inserted = updated = 0
    for offset in range(0, len(vacancies), chunk_size):
        chunk = vacancies[offset : offset + chunk_size]
        with factory() as connection, connection.transaction():
            new_count, updated_count = VacancyRepository(connection).upsert_batch(
                source["employer_id"],
                source_id,
                source["source_url"],
                chunk,
                cleanup_expired=False,
            )
            received += len(chunk)
            inserted += new_count
            updated += updated_count
            ExtractionRunRepository(connection).update_progress(
                run_id, received, inserted, updated
            )
        await _enrich_persisted_chunk(factory, source_id, chunk)
    if vacancies:
        with factory() as connection, connection.transaction():
            VacancyRepository(connection).delete_expired_vacancies(source_id)
    return received, inserted, updated


async def _enrich_persisted_chunk(factory, source_id, chunk) -> None:
    try:
        enriched = await asyncio.to_thread(enrich_vacancies, factory, chunk)
    except Exception:
        logger.exception(
            "Vacancy AI enrichment failed; retaining original descriptions"
        )
        return
    changed = [
        vacancy
        for original, vacancy in zip(chunk, enriched)
        if vacancy.description != original.description
    ]
    if not changed:
        return
    try:
        with factory() as connection, connection.transaction():
            VacancyRepository(connection).update_descriptions(source_id, changed)
    except Exception:
        logger.exception(
            "Could not save AI summaries; original vacancies remain available"
        )
