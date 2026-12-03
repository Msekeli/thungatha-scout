from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_run_history_operations import (
    ExtractionRunHistoryOperations,
)


class ExtractionRunRepository(ExtractionRunHistoryOperations):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def create(
        self,
        source_id: UUID,
        batch_id: UUID | None = None,
        batch_source_id: UUID | None = None,
    ) -> UUID:
        tracked_source_id = (batch_source_id or source_id) if batch_id else None
        row = self._connection.execute(
            "INSERT INTO extraction_runs "
            "(source_id, batch_id, batch_source_id, outcome) "
            "VALUES (%s, %s, %s, 'running') RETURNING id",
            (source_id, batch_id, tracked_source_id),
        ).fetchone()
        return row["id"]

    def finish(
        self,
        run_id: UUID,
        outcome: str,
        received: int,
        inserted: int,
        updated: int,
        complete: bool,
        detail: str | None,
        unchanged: int = 0,
        excluded_freshness: int = 0,
        excluded_location: int = 0,
    ) -> dict[str, Any]:
        run = self._connection.execute(
            "SELECT source_id, started_at, batch_id FROM extraction_runs "
            "WHERE id = %s FOR UPDATE",
            (run_id,),
        ).fetchone()
        batch_state = (
            self._connection.execute(
                "SELECT state FROM extraction_batches WHERE id = %s FOR SHARE",
                (run["batch_id"],),
            ).fetchone()["state"]
            if run["batch_id"]
            else "running"
        )
        if complete and outcome in ("success", "empty") and batch_state != "running":
            complete, detail = (
                False,
                detail or "Batch stop requested; reconciliation deferred.",
            )
        successful = complete and outcome in ("success", "empty")
        previous = self._connection.execute(
            "SELECT EXISTS (SELECT 1 FROM extraction_runs "
            "WHERE source_id = %s AND id <> %s AND complete = TRUE "
            "AND outcome IN ('success', 'empty') "
            "AND COALESCE(detail, '') NOT LIKE "
            "'Matched registered %% delegated extraction.') AS exists",
            (run["source_id"], run_id),
        ).fetchone()["exists"]
        baseline = successful and not previous
        missing = 0
        if successful and previous:
            rows = self._connection.execute(
                "UPDATE vacancies SET status = 'possibly_expired', updated_at = NOW() "
                "WHERE source_id = %s AND status = 'active' AND archived_at IS NULL "
                "AND last_seen_at < %s RETURNING id",
                (run["source_id"], run["started_at"]),
            ).fetchall()
            missing = len(rows)
        added = 0 if baseline or not successful else inserted
        return self._connection.execute(
            "UPDATE extraction_runs SET outcome = %s, finished_at = NOW(), "
            "jobs_received = %s, jobs_inserted = %s, jobs_updated = %s, "
            "jobs_added = %s, jobs_missing = %s, jobs_unchanged = %s, "
            "jobs_excluded_freshness = %s, jobs_excluded_location = %s, "
            "is_baseline = %s, complete = %s, detail = %s WHERE id = %s RETURNING *",
            (
                outcome,
                received,
                inserted,
                updated,
                added,
                missing,
                unchanged,
                excluded_freshness,
                excluded_location,
                baseline,
                complete,
                detail,
                run_id,
            ),
        ).fetchone()
