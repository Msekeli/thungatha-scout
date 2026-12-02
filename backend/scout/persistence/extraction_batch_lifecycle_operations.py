from uuid import UUID


class ExtractionBatchLifecycleOperations:
    def heartbeat(self, batch_id: UUID, token: UUID) -> None:
        self._connection.execute(
            "UPDATE extraction_batches SET heartbeat_at = NOW() "
            "WHERE id = %s AND worker_token = %s AND state IN "
            "('running', 'pause_requested', 'cancel_requested')",
            (batch_id, token),
        )

    def set_current_source(self, batch_id: UUID, source_id: UUID) -> None:
        self._connection.execute(
            "UPDATE extraction_batches SET current_source_id = %s "
            "WHERE id = %s AND state = 'running'",
            (source_id, batch_id),
        )

    def record_source(self, batch_id: UUID, result: dict) -> None:
        failed = result.get("outcome") not in ("success", "empty")
        self._connection.execute(
            "UPDATE extraction_batches SET completed_sources = completed_sources + 1, "
            "successful_sources = successful_sources + %s, "
            "failed_sources = failed_sources + %s, "
            "vacancies_received = vacancies_received + %s, "
            "vacancies_inserted = vacancies_inserted + %s, "
            "vacancies_updated = vacancies_updated + %s "
            "WHERE id = %s",
            (int(not failed), int(failed), result.get("jobs_received", 0),
             result.get("jobs_inserted", 0), result.get("jobs_updated", 0), batch_id),
        )

    def transition(self, batch_id: UUID, allowed: tuple[str, ...],
                   target: str, detail: str | None = None) -> bool:
        row = self._connection.execute(
            "UPDATE extraction_batches SET state = %s, detail = %s, "
            "finished_at = CASE WHEN %s IN "
            "('cancelled', 'succeeded', 'partial', 'failed', 'interrupted') "
            "THEN NOW() ELSE finished_at END "
            "WHERE id = %s AND state = ANY(%s) RETURNING id",
            (target, detail, target, batch_id, list(allowed)),
        ).fetchone()
        return row is not None
