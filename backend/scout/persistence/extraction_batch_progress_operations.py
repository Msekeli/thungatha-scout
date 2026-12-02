from uuid import UUID


class ExtractionBatchProgressOperations:
    def record_source(self, batch_id: UUID) -> None:
        latest = (
            "SELECT DISTINCT ON (batch_source_id) batch_source_id, outcome, complete, "
            "jobs_received, jobs_inserted, jobs_updated, jobs_added, "
            "jobs_missing, is_baseline FROM extraction_runs "
            "WHERE batch_id = %s ORDER BY batch_source_id, started_at DESC, id DESC"
        )
        query = (
            "UPDATE extraction_batches SET "
            "completed_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE outcome <> 'running'), "
            "successful_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE complete AND outcome IN ('success', 'empty')), "
            "failed_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE outcome <> 'running' AND (NOT complete OR "
            "outcome NOT IN ('success', 'empty'))), "
            "vacancies_received = (SELECT COALESCE(SUM(jobs_received), 0) FROM ("
            + latest
            + ") x), "
            "vacancies_inserted = (SELECT COALESCE(SUM(jobs_inserted), 0) FROM ("
            + latest
            + ") x), "
            "vacancies_updated = (SELECT COALESCE(SUM(jobs_updated), 0) FROM ("
            + latest
            + ") x), "
            "vacancies_added = (SELECT COALESCE(SUM(jobs_added), 0) FROM ("
            + latest
            + ") x), "
            "vacancies_missing = (SELECT COALESCE(SUM(jobs_missing), 0) FROM ("
            + latest
            + ") x), "
            "baseline_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE is_baseline) WHERE id = %s"
        )
        self._connection.execute(query, (batch_id,) * 10)
