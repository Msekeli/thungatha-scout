from typing import Any
from uuid import UUID


class ExtractionRunHistoryOperations:
    def update_progress(
        self, run_id: UUID, received: int, inserted: int, updated: int
    ) -> None:
        self._connection.execute(
            "UPDATE extraction_runs SET jobs_received = %s, jobs_inserted = %s, "
            "jobs_updated = %s WHERE id = %s AND outcome = 'running'",
            (received, inserted, updated, run_id),
        )

    def list_for_source(self, source_id: UUID) -> list[dict[str, Any]]:
        return self._connection.execute(
            "SELECT * FROM extraction_runs WHERE source_id = %s "
            "ORDER BY started_at DESC LIMIT 20",
            (source_id,),
        ).fetchall()

    def list_latest_for_all_sources(self) -> list[dict[str, Any]]:
        return self._connection.execute(
            "SELECT id, source_id, outcome, jobs_received, jobs_inserted, "
            "jobs_updated, jobs_added, jobs_missing, is_baseline, complete, "
            "detail, started_at, finished_at FROM (SELECT *, ROW_NUMBER() "
            "OVER (PARTITION BY source_id ORDER BY started_at DESC) "
            "AS source_rank FROM extraction_runs) AS ranked "
            "WHERE source_rank <= 20 ORDER BY source_id, started_at DESC"
        ).fetchall()
