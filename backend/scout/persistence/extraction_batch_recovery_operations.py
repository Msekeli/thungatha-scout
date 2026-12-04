from uuid import UUID


class ExtractionBatchRecoveryOperations:
    def recover_stale(self, batch_id: UUID, seconds: int) -> bool:
        state = self._connection.execute(
            "SELECT state FROM extraction_batches WHERE id = %s FOR UPDATE",
            (batch_id,),
        ).fetchone()
        if not state:
            return False
        if state["state"] == "cancel_requested":
            return self._recover_cancelled(batch_id, seconds)
        row = self._connection.execute(
            "UPDATE extraction_batches SET state = 'interrupted', finished_at = NOW(), "
            "current_source_id = NULL, current_stage = NULL, "
            "detail = 'Worker heartbeat expired; manual review is required.' "
            "WHERE id = %s AND state IN ('queued', 'running', 'pause_requested') "
            "AND COALESCE(heartbeat_at, created_at) "
            "< NOW() - (%s * INTERVAL '1 second') RETURNING id",
            (batch_id, seconds),
        ).fetchone()
        if row:
            self._interrupt_children(batch_id, "Parent worker was interrupted.")
        return row is not None

    def _recover_cancelled(self, batch_id: UUID, seconds: int) -> bool:
        row = self._connection.execute(
            "UPDATE extraction_batches SET state = 'cancelled', finished_at = NOW(), "
            "current_source_id = NULL, current_stage = NULL, "
            "detail = 'Cancellation completed after the worker stopped responding.' "
            "WHERE id = %s AND state = 'cancel_requested' "
            "AND COALESCE(heartbeat_at, created_at) "
            "< NOW() - (%s * INTERVAL '1 second') RETURNING id",
            (batch_id, seconds),
        ).fetchone()
        if row:
            self._connection.execute(
                "DELETE FROM extraction_runs WHERE batch_id = %s "
                "AND (outcome = 'running' OR NOT complete)",
                (batch_id,),
            )
            self.record_source(batch_id)
        return row is not None

    def interrupt(self, batch_id: UUID, detail: str) -> None:
        self._connection.execute(
            "UPDATE extraction_batches SET state = 'interrupted', "
            "finished_at = NOW(), current_source_id = NULL, current_stage = NULL, "
            "detail = %s WHERE id = %s AND state IN "
            "('queued', 'running', 'pause_requested', 'cancel_requested')",
            (detail, batch_id),
        )
        self._interrupt_children(batch_id, detail)

    def _interrupt_children(self, batch_id: UUID, detail: str) -> None:
        self._connection.execute(
            "UPDATE extraction_runs SET outcome = 'transient_failure', "
            "finished_at = NOW(), complete = FALSE, detail = %s "
            "WHERE batch_id = %s AND outcome = 'running'",
            (detail, batch_id),
        )

    def completed_source_ids(self, batch_id: UUID) -> set[UUID]:
        rows = self._connection.execute(
            "SELECT DISTINCT ON (batch_source_id) batch_source_id, outcome, complete "
            "FROM extraction_runs WHERE batch_id = %s "
            "ORDER BY batch_source_id, started_at DESC, id DESC",
            (batch_id,),
        ).fetchall()
        return {
            row["batch_source_id"]
            for row in rows
            if row["complete"] and row["outcome"] in ("success", "empty")
        }
