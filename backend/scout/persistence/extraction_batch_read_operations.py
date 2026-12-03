from uuid import UUID


class ExtractionBatchReadOperations:
    def get(self, batch_id: UUID) -> dict | None:
        return self._connection.execute(
            "SELECT * FROM extraction_batches WHERE id = %s", (batch_id,)
        ).fetchone()

    def get_by_key(self, key: str) -> dict | None:
        return self._connection.execute(
            "SELECT * FROM extraction_batches WHERE idempotency_key = %s",
            (key,),
        ).fetchone()

    def get_current(self) -> dict | None:
        return self._connection.execute(
            "SELECT * FROM extraction_batches ORDER BY "
            "CASE WHEN state IN ('queued', 'running', 'pause_requested', "
            "'paused', 'cancel_requested') THEN 0 ELSE 1 END, "
            "created_at DESC LIMIT 1"
        ).fetchone()

    def with_source_progress(self, batch: dict | None) -> dict | None:
        if batch is None:
            return None
        return {**batch, "source_progress": self.list_source_progress(batch["id"])}

    def list_source_progress(self, batch_id: UUID) -> list[dict]:
        return self._connection.execute(
            "SELECT source.id AS source_id, employer.name AS employer_name, "
            "source.adapter_key, source.source_url, "
            "CASE WHEN run.id IS NULL THEN 'pending' "
            "WHEN run.outcome = 'running' THEN 'running' "
            "WHEN run.complete AND run.outcome IN ('success', 'empty') "
            "THEN 'succeeded' ELSE run.outcome END AS status, "
            "run.jobs_received, run.jobs_inserted, run.jobs_updated, run.jobs_unchanged, "
            "run.jobs_excluded_freshness, run.jobs_excluded_location, "
            "run.detail, run.started_at, run.finished_at "
            "FROM jsonb_to_recordset((SELECT source_snapshot "
            "FROM extraction_batches WHERE id = %s)) "
            "AS snapshot(id UUID, adapter_key TEXT) "
            "JOIN employer_sources source ON source.id = snapshot.id "
            "JOIN employers employer ON employer.id = source.employer_id "
            "LEFT JOIN LATERAL (SELECT id, outcome, complete, jobs_received, "
            "jobs_inserted, jobs_updated, jobs_unchanged, jobs_excluded_freshness, "
            "jobs_excluded_location, detail, started_at, finished_at "
            "FROM extraction_runs WHERE batch_id = %s "
            "AND batch_source_id = source.id "
            "ORDER BY started_at DESC, id DESC LIMIT 1) run ON TRUE "
            "ORDER BY CASE WHEN run.outcome = 'running' THEN 0 "
            "WHEN run.id IS NULL THEN 1 ELSE 2 END, employer.name, source.source_url",
            (batch_id, batch_id),
        ).fetchall()

    def list_registered_sources(self) -> list[dict]:
        return self._connection.execute(
            "SELECT s.id, s.adapter_key FROM employer_sources s "
            "JOIN employers e ON e.id = s.employer_id "
            "ORDER BY e.name, s.created_at, s.id"
        ).fetchall()
