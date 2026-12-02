from uuid import UUID


class ExtractionBatchLifecycleOperations:
    def heartbeat(self, batch_id: UUID, token: UUID) -> None:
        self._connection.execute(
            "UPDATE extraction_batches SET heartbeat_at = NOW() "
            "WHERE id = %s AND worker_token = %s AND state IN "
            "('running', 'pause_requested', 'cancel_requested')",
            (batch_id, token),
        )

    def resume(self, batch_id: UUID, token: UUID) -> bool:
        row = self._connection.execute(
            "UPDATE extraction_batches SET state = 'running', worker_token = %s, "
            "heartbeat_at = NOW(), finished_at = NULL, detail = NULL "
            "WHERE id = %s AND state = 'paused' RETURNING id",
            (token, batch_id),
        ).fetchone()
        return row is not None

    def recover_stale(self, batch_id: UUID, seconds: int) -> bool:
        row = self._connection.execute(
            "UPDATE extraction_batches SET state = 'interrupted', finished_at = NOW(), "
            "detail = 'Worker heartbeat expired; manual review is required.' "
            "WHERE id = %s AND state IN ('queued', 'running', 'pause_requested', "
            "'cancel_requested') AND COALESCE(heartbeat_at, created_at) "
            "< NOW() - (%s * INTERVAL '1 second') RETURNING id",
            (batch_id, seconds),
        ).fetchone()
        if row:
            self._connection.execute(
                "UPDATE extraction_runs SET outcome = 'transient_failure', "
                "finished_at = NOW(), complete = FALSE, "
                "detail = 'Parent worker was interrupted.' "
                "WHERE batch_id = %s AND outcome = 'running'",
                (batch_id,),
            )
        return row is not None

    def completed_source_ids(self, batch_id: UUID) -> set[UUID]:
        rows = self._connection.execute(
            "SELECT DISTINCT ON (source_id) source_id, outcome, complete "
            "FROM extraction_runs WHERE batch_id = %s "
            "ORDER BY source_id, started_at DESC", (batch_id,)
        ).fetchall()
        return {
            row["source_id"] for row in rows
            if row["complete"] and row["outcome"] in ("success", "empty")
        }

    def set_current_source(self, batch_id: UUID, source_id: UUID) -> None:
        self._connection.execute(
            "UPDATE extraction_batches SET current_source_id = %s "
            "WHERE id = %s AND state = 'running'", (source_id, batch_id)
        )

    def record_source(self, batch_id: UUID) -> None:
        latest = (
            "SELECT DISTINCT ON (source_id) source_id, outcome, complete, "
            "jobs_received, jobs_inserted, jobs_updated FROM extraction_runs "
            "WHERE batch_id = %s ORDER BY source_id, started_at DESC"
        )
        self._connection.execute(
            "UPDATE extraction_batches SET "
            "completed_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE complete AND outcome IN ('success', 'empty')), "
            "successful_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE complete AND outcome IN ('success', 'empty')), "
            "failed_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE NOT complete OR outcome NOT IN ('success', 'empty')), "
            "vacancies_received = (SELECT COALESCE(SUM(jobs_received), 0) FROM (" + latest + ") x), "
            "vacancies_inserted = (SELECT COALESCE(SUM(jobs_inserted), 0) FROM (" + latest + ") x), "
            "vacancies_updated = (SELECT COALESCE(SUM(jobs_updated), 0) FROM (" + latest + ") x) "
            "WHERE id = %s",
            (batch_id, batch_id, batch_id, batch_id, batch_id, batch_id, batch_id),
        )

    def transition(
        self, batch_id: UUID, allowed: tuple[str, ...],
        target: str, detail: str | None = None
    ) -> bool:
        row = self._connection.execute(
            "UPDATE extraction_batches SET state = %s, detail = %s, "
            "finished_at = CASE WHEN %s IN "
            "('cancelled', 'succeeded', 'partial', 'failed', 'interrupted') "
            "THEN NOW() ELSE finished_at END "
            "WHERE id = %s AND state = ANY(%s) RETURNING id",
            (target, detail, target, batch_id, list(allowed)),
        ).fetchone()
        return row is not None
