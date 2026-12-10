from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.vacancy_ingestion.extraction_error_diagnostics import safe_exception_detail


def finish_failed_source_extraction(factory, run_id, error, writer):
    cause = error.__cause__ or error
    detail = safe_exception_detail(cause)
    with factory() as connection, connection.transaction():
        return ExtractionRunRepository(connection).finish(
            run_id,
            "persistence_failure",
            writer.received,
            writer.inserted,
            writer.updated,
            False,
            f"Extraction persistence failed: {detail}",
            writer.unchanged,
            writer.excluded_freshness,
            reconcile_missing=not writer.insert_only,
            diagnostics={**writer.diagnostics(), "persistence_error": detail},
        )


def finish_cancelled_source_extraction(factory, run_id, writer):
    with factory() as connection, connection.transaction():
        ExtractionRunRepository(connection).delete_cancelled(run_id)


def finish_source_extraction(connection, run_id, result, writer):
    diagnostics = {
        "adapter": {
            "outcome": result.outcome,
            "complete": result.complete,
            "pages_fetched": result.pages_fetched,
            "reported_total": result.total_vacancies,
            **dict(result.diagnostics),
        },
        **writer.diagnostics(),
    }
    return ExtractionRunRepository(connection).finish(
        run_id,
        result.outcome,
        writer.received,
        writer.inserted,
        writer.updated,
        result.complete,
        result.detail,
        writer.unchanged,
        writer.excluded_freshness,
        reconcile_missing=not writer.insert_only,
        diagnostics=diagnostics,
    )
