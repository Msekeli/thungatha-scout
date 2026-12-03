from scout.persistence.extraction_run_repository import ExtractionRunRepository


def finish_failed_source_extraction(factory, run_id, error, writer):
    with factory() as connection, connection.transaction():
        return ExtractionRunRepository(connection).finish(
            run_id,
            "persistence_failure",
            writer.received,
            writer.inserted,
            writer.updated,
            False,
            f"Extraction persistence failed ({type(error).__name__}).",
            writer.unchanged,
            writer.excluded_freshness,
            reconcile_missing=not writer.insert_only,
        )


def finish_cancelled_source_extraction(factory, run_id, writer):
    with factory() as connection, connection.transaction():
        return ExtractionRunRepository(connection).finish(
            run_id,
            "transient_failure",
            writer.received,
            writer.inserted,
            writer.updated,
            False,
            "Source extraction was cancelled before completion.",
            writer.unchanged,
            writer.excluded_freshness,
            reconcile_missing=False,
        )


def finish_source_extraction(connection, run_id, result, writer):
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
    )
