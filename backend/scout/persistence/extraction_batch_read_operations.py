from uuid import UUID


def _without_legacy_location_counter(batch: dict | None) -> dict | None:
    if batch is not None:
        batch.pop("vacancies_excluded_location", None)
    return batch


class ExtractionBatchReadOperations:
    def get(self, batch_id: UUID) -> dict | None:
        batch = self._connection.execute(
            "SELECT * FROM extraction_batches WHERE id = %s", (batch_id,)
        ).fetchone()
        return _without_legacy_location_counter(batch)

    def get_by_key(self, key: str) -> dict | None:
        batch = self._connection.execute(
            "SELECT * FROM extraction_batches WHERE idempotency_key = %s",
            (key,),
        ).fetchone()
        return _without_legacy_location_counter(batch)

    def get_current(self) -> dict | None:
        batch = self._connection.execute(
            "SELECT * FROM extraction_batches WHERE state IN "
            "('queued', 'running', 'pause_requested', 'paused', 'cancel_requested') "
            "ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        return _without_legacy_location_counter(batch)

    def list_recent(self, limit: int = 20) -> list[dict]:
        batches = self._connection.execute(
            "SELECT * FROM extraction_batches ORDER BY created_at DESC LIMIT %s",
            (limit,),
        ).fetchall()
        return [_without_legacy_location_counter(batch) for batch in batches]

    def with_source_progress(self, batch: dict | None) -> dict | None:
        if batch is None:
            return None
        _without_legacy_location_counter(batch)
        return {**batch, "source_progress": self.list_source_progress(batch["id"])}

    def list_source_progress(self, batch_id: UUID) -> list[dict]:
        return self._connection.execute(
            "SELECT snapshot.id AS source_id, "
            "COALESCE(employer.name, snapshot.employer_name) AS employer_name, "
            "COALESCE(source.adapter_key, snapshot.adapter_key) AS adapter_key, "
            "COALESCE(source.source_url, snapshot.source_url) AS source_url, "
            "CASE WHEN batch.current_source_id = snapshot.id "
            "THEN batch.current_stage END AS current_stage, "
            "CASE WHEN run.id IS NULL AND batch.state IN ('cancelled', 'interrupted') "
            "THEN batch.state WHEN batch.current_source_id = snapshot.id "
            "AND run.id IS NULL THEN 'running' WHEN run.id IS NULL THEN 'pending' "
            "WHEN run.outcome = 'running' THEN 'running' "
            "WHEN run.outcome = 'empty' AND run.complete THEN 'empty' "
            "WHEN run.outcome IN ('success', 'empty') AND NOT run.complete "
            "THEN 'partial' WHEN run.complete AND run.outcome = 'success' "
            "THEN 'succeeded' ELSE run.outcome END AS status, "
            "run.jobs_received, run.jobs_inserted, run.jobs_updated, run.jobs_unchanged, "
            "run.jobs_excluded_freshness, run.diagnostics, "
            "run.detail, run.started_at, run.finished_at "
            "FROM jsonb_to_recordset((SELECT source_snapshot "
            "FROM extraction_batches WHERE id = %s)) "
            "AS snapshot(id UUID, adapter_key TEXT, source_url TEXT, employer_name TEXT) "
            "LEFT JOIN extraction_batches batch ON batch.id = %s "
            "LEFT JOIN employer_sources source ON source.id = snapshot.id "
            "LEFT JOIN employers employer ON employer.id = source.employer_id "
            "LEFT JOIN LATERAL (SELECT id, outcome, complete, jobs_received, "
            "jobs_inserted, jobs_updated, jobs_unchanged, jobs_excluded_freshness, "
            "diagnostics, detail, started_at, finished_at "
            "FROM extraction_runs WHERE batch_id = batch.id "
            "AND batch_source_id = snapshot.id "
            "ORDER BY started_at DESC, id DESC LIMIT 1) run ON TRUE "
            "ORDER BY CASE WHEN run.outcome = 'running' THEN 0 "
            "WHEN run.id IS NULL THEN 1 ELSE 2 END, employer_name, source_url",
            (batch_id, batch_id),
        ).fetchall()

    def list_registered_sources(self) -> list[dict]:
        return self._connection.execute(
            "SELECT s.id, s.adapter_key, s.source_url, e.name AS employer_name "
            "FROM employer_sources s JOIN employers e ON e.id = s.employer_id "
            "ORDER BY e.name, s.created_at, s.id"
        ).fetchall()
