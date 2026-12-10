from uuid import UUID

from scout.settings import get_settings
from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.vacancy_ingestion.vacancy_chunk_writer import VacancyChunkWriter


def create_vacancy_writer(factory, source, source_id, run_id, batch_id):
    return VacancyChunkWriter(
        factory,
        source,
        source_id,
        run_id,
        get_settings().extraction_persistence_chunk_size,
        insert_only=batch_id is not None,
    )


def finish_vacancy_run(
    connection,
    run_id: UUID,
    outcome: str,
    writer: VacancyChunkWriter,
    complete: bool,
    detail: str | None,
    diagnostics: dict | None = None,
):
    evidence = {**writer.diagnostics(), **(diagnostics or {})}
    return ExtractionRunRepository(connection).finish(
        run_id,
        outcome,
        writer.received,
        writer.inserted,
        writer.updated,
        complete,
        detail,
        writer.unchanged,
        writer.excluded_freshness,
        reconcile_missing=not writer.insert_only,
        diagnostics=evidence,
    )
