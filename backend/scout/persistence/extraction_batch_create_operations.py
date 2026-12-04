from uuid import UUID

from psycopg.types.json import Jsonb


class ExtractionBatchCreateOperations:
    def create(self, key: str, sources: list[dict]) -> dict:
        snapshot = [
            {
                "id": str(source["id"]),
                "adapter_key": source["adapter_key"],
                "source_url": source["source_url"],
                "employer_name": source["employer_name"],
            }
            for source in sources
        ]
        return self._connection.execute(
            "INSERT INTO extraction_batches "
            "(idempotency_key, state, source_snapshot, source_count) "
            "VALUES (%s, 'queued', %s, %s) RETURNING *",
            (key, Jsonb(snapshot), len(snapshot)),
        ).fetchone()

    def set_worker(self, batch_id: UUID, token: UUID) -> None:
        self._connection.execute(
            "UPDATE extraction_batches SET worker_token = %s, "
            "state = 'running', started_at = COALESCE(started_at, NOW()), "
            "heartbeat_at = NOW() WHERE id = %s AND state = 'queued'",
            (token, batch_id),
        )
