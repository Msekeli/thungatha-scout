from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.vacancy_ingestion.career_page_vacancy_staging_repository import (
    CareerPageVacancyStagingRepository,
)


def finish_staged_crawl(factory, run_id, outcome, writer, complete, detail):
    with factory() as connection, connection.transaction():
        CareerPageVacancyStagingRepository(connection).delete_run(run_id)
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
            diagnostics=writer.diagnostics(),
        )


def finish_crawl_run(factory, run_id, outcome, detail, complete=False):
    with factory() as connection, connection.transaction():
        CareerPageVacancyStagingRepository(connection).delete_run(run_id)
        return ExtractionRunRepository(connection).finish(
            run_id, outcome, 0, 0, 0, complete, detail
        )
