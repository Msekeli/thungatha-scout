from uuid import UUID


class ExtractionBatchProgressOperations:
    def record_source(self, batch_id: UUID) -> None:
        latest = (
            "SELECT DISTINCT ON (batch_source_id) batch_source_id, outcome, complete, "
            "jobs_received, jobs_inserted, jobs_updated, jobs_added, jobs_missing, "
            "jobs_unchanged, jobs_excluded_freshness, jobs_excluded_location, "
            "is_baseline FROM extraction_runs WHERE batch_id = %s "
            "ORDER BY batch_source_id, started_at DESC, id DESC"
        )
        totals = {
            "vacancies_received": "jobs_received",
            "vacancies_inserted": "jobs_inserted",
            "vacancies_updated": "jobs_updated",
            "vacancies_added": "jobs_added",
            "vacancies_missing": "jobs_missing",
            "vacancies_unchanged": "jobs_unchanged",
            "vacancies_excluded_freshness": "jobs_excluded_freshness",
            "vacancies_excluded_location": "jobs_excluded_location",
        }
        assignments = [
            "completed_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE outcome <> 'running')",
            "successful_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE complete AND outcome IN ('success', 'empty'))",
            "failed_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE outcome <> 'running' AND (NOT complete OR "
            "outcome NOT IN ('success', 'empty')))",
        ]
        for target, source in totals.items():
            assignments.append(
                f"{target} = (SELECT COALESCE(SUM({source}), 0) FROM ({latest}) x)"
            )
        assignments.append(
            "baseline_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE is_baseline)"
        )
        query = (
            "UPDATE extraction_batches SET " + ", ".join(assignments) + " WHERE id = %s"
        )
        self._connection.execute(query, (batch_id,) * (len(assignments) + 1))
