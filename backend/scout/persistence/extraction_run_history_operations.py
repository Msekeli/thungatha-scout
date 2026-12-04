from typing import Any
from uuid import UUID


class ExtractionRunHistoryOperations:
    def update_progress(
        self,
        run_id: UUID,
        received: int,
        inserted: int,
        updated: int,
        unchanged: int = 0,
        excluded_freshness: int = 0,
    ) -> None:
        self._connection.execute(
            "UPDATE extraction_runs SET jobs_received = %s, jobs_inserted = %s, "
            "jobs_updated = %s, jobs_unchanged = %s, "
            "jobs_excluded_freshness = %s WHERE id = %s AND outcome = 'running'",
            (received, inserted, updated, unchanged, excluded_freshness, run_id),
        )

    def delete_cancelled(self, run_id: UUID) -> None:
        self._connection.execute(
            "DELETE FROM extraction_runs WHERE id = %s AND outcome = 'running'",
            (run_id,),
        )

    def delete_incomplete_batch_runs(self, batch_id: UUID) -> None:
        self._connection.execute(
            "DELETE FROM extraction_runs WHERE batch_id = %s "
            "AND (outcome = 'running' OR NOT complete)",
            (batch_id,),
        )

    def list_for_source(self, source_id: UUID) -> list[dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT * FROM extraction_runs WHERE source_id = %s "
            "ORDER BY started_at DESC LIMIT 20",
            (source_id,),
        ).fetchall()
        return [
            {
                key: value
                for key, value in row.items()
                if key != "jobs_excluded_location"
            }
            for row in rows
        ]

    def list_latest_for_all_sources(self) -> list[dict[str, Any]]:
        return self._connection.execute(
            "SELECT id, source_id, outcome, jobs_received, jobs_inserted, "
            "jobs_updated, jobs_unchanged, jobs_excluded_freshness, "
            "jobs_added, jobs_missing, is_baseline, complete, detail, diagnostics, "
            "started_at, finished_at FROM (SELECT *, ROW_NUMBER() OVER "
            "(PARTITION BY source_id ORDER BY started_at DESC) AS source_rank "
            "FROM extraction_runs) AS ranked WHERE source_rank <= 20 "
            "ORDER BY source_id, started_at DESC"
        ).fetchall()
