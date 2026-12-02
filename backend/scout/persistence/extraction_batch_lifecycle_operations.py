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
            "heartbeat_at = NOW(), pause_requested_at = NULL, "
            "finished_at = NULL, detail = NULL "
            "WHERE id = %s AND state = 'paused' RETURNING id",
            (token, batch_id),
        ).fetchone()
        return row is not None

    def set_current_source(self, batch_id: UUID, source_id: UUID) -> None:
        self._connection.execute(
            "UPDATE extraction_batches SET current_source_id = %s, "
            "current_stage = 'extracting' "
            "WHERE id = %s AND state = 'running'",
            (source_id, batch_id),
        )

    def record_source(self, batch_id: UUID) -> None:
        latest = (
            "SELECT DISTINCT ON (source_id) source_id, outcome, complete, "
            "jobs_received, jobs_inserted, jobs_updated, jobs_added, "
            "jobs_missing, is_baseline FROM extraction_runs "
            "WHERE batch_id = %s ORDER BY source_id, started_at DESC, id DESC"
        )
        self._connection.execute(
            "UPDATE extraction_batches SET "
            "completed_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE outcome <> 'running'), "
            "successful_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE complete AND outcome IN ('success', 'empty')), "
            "failed_sources = (SELECT COUNT(*) FROM (" + latest + ") x "
            "WHERE NOT complete OR outcome NOT IN ('success', 'empty')), "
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
            "WHERE is_baseline) "
            "WHERE id = %s",
            (batch_id, batch_id, batch_id, batch_id, batch_id, batch_id,
             batch_id, batch_id, batch_id, batch_id),
        )

    def transition(
        self,
        batch_id: UUID,
        allowed: tuple[str, ...],
        target: str,
        detail: str | None = None,
    ) -> bool:
        row = self._connection.execute(
            "UPDATE extraction_batches SET state = %s, detail = %s, "
            "current_source_id = CASE WHEN %s IN "
            "('paused', 'cancelled', 'succeeded', 'partial', 'failed', 'interrupted') "
            "THEN NULL ELSE current_source_id END, "
            "current_stage = CASE WHEN %s IN "
            "('paused', 'cancelled', 'succeeded', 'partial', 'failed', 'interrupted') "
            "THEN NULL ELSE current_stage END, "
            "pause_requested_at = CASE WHEN %s = 'pause_requested' THEN NOW() "
            "ELSE pause_requested_at END, "
            "cancel_requested_at = CASE WHEN %s IN ('cancel_requested', 'cancelled') "
            "THEN NOW() ELSE cancel_requested_at END, "
            "finished_at = CASE WHEN %s IN "
            "('cancelled', 'succeeded', 'partial', 'failed', 'interrupted') "
            "THEN NOW() ELSE finished_at END "
            "WHERE id = %s AND state = ANY(%s) RETURNING id",
            (
                target,
                detail,
                target,
                target,
                target,
                target,
                target,
                batch_id,
                list(allowed),
            ),
        ).fetchone()
        return row is not None
