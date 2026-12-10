from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.vacancy_ingestion.source_extraction_pipeline import finish_vacancy_run
from scout.vacancy_ingestion.extraction_error_diagnostics import safe_exception_detail


def finish_failed_source_extraction(factory, run_id, error, writer):
    cause = error.__cause__ or error
    detail = safe_exception_detail(cause)
    with factory() as connection, connection.transaction():
        return finish_vacancy_run(
            connection,
            run_id,
            "persistence_failure",
            writer,
            False,
            f"Extraction persistence failed: {detail}",
            {"persistence_error": detail},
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
    return finish_vacancy_run(
        connection,
        run_id,
        result.outcome,
        writer,
        result.complete,
        result.detail,
        diagnostics,
    )
