from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.vacancy_ingestion.source_extraction_pipeline import finish_vacancy_run
from scout.vacancy_ingestion.career_page_vacancy_staging_repository import (
    CareerPageVacancyStagingRepository,
)


def finish_staged_crawl(
    factory, run_id, outcome, writer, complete, detail, diagnostics=None
):
    with factory() as connection, connection.transaction():
        CareerPageVacancyStagingRepository(connection).delete_run(run_id)
        return finish_vacancy_run(
            connection, run_id, outcome, writer, complete, detail, diagnostics
        )


def finish_crawl_run(
    factory, run_id, outcome, detail, complete=False, diagnostics=None
):
    with factory() as connection, connection.transaction():
        CareerPageVacancyStagingRepository(connection).delete_run(run_id)
        return ExtractionRunRepository(connection).finish(
            run_id,
            outcome,
            0,
            0,
            0,
            complete,
            detail,
            diagnostics=diagnostics or {},
        )
