from contextlib import nullcontext

from pydantic import BaseModel

from scout.ai.postgres_ai_cache import PostgresAIResultCache


class CacheResult(BaseModel):
    label: str


class FakeConnection:
    def __init__(self, row=None):
        self.row = row
        self.calls = []

    def __call__(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def transaction(self):
        return nullcontext()

    def execute(self, query, parameters):
        self.calls.append((query, parameters))
        return self

    def fetchone(self):
        return self.row


def test_postgres_cache_validates_payload_against_requested_schema() -> None:
    connection = FakeConnection({"structured_content": {"label": "verified"}})
    cache = PostgresAIResultCache(connection)
    assert cache.get("cache-key", CacheResult) == CacheResult(label="verified")


def test_postgres_cache_stores_versioned_validated_result() -> None:
    connection = FakeConnection()
    cache = PostgresAIResultCache(connection, max_entries=250)
    cache.set("cache-key", "prompt-v2", CacheResult(label="verified"))
    query, parameters = connection.calls[0]
    assert "ON CONFLICT (content_hash) DO NOTHING" in query
    assert parameters[0:2] == ("cache-key", "prompt-v2")
    cleanup_query, cleanup_parameters = connection.calls[1]
    assert "ORDER BY created_at DESC" in cleanup_query
    assert cleanup_parameters == (250,)
