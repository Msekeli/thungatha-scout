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

    def eligible_sources(self) -> list[dict]:
        return self._connection.execute(
            "SELECT s.id, s.adapter_key FROM employer_sources s "
            "JOIN employers e ON e.id = s.employer_id "
            "WHERE e.status = 'approved' AND s.status = 'verified' "
            "AND s.permission_status = 'allowed' "
            "ORDER BY e.name, s.created_at, s.id"
        ).fetchall()
