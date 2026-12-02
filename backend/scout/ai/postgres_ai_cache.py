from typing import TypeVar

from pydantic import BaseModel
from psycopg.types.json import Jsonb

from scout.ai.ai_cache import AIResultCache

TResult = TypeVar("TResult", bound=BaseModel)


class PostgresAIResultCache:
    def __init__(self, connection_factory) -> None:
        self._connection_factory = connection_factory

    def get(self, key: str, result_type: type[TResult]) -> TResult | None:
        with self._connection_factory() as connection, connection.transaction():
            row = connection.execute(
                "SELECT structured_content FROM ai_enrichment_cache "
                "WHERE content_hash = %s",
                (key,),
            ).fetchone()
        if not row:
            return None
        return result_type.model_validate(row["structured_content"])

    def set(self, key: str, prompt_version: str, result: BaseModel) -> None:
        with self._connection_factory() as connection, connection.transaction():
            connection.execute(
                "INSERT INTO ai_enrichment_cache "
                "(content_hash, prompt_version, structured_content) "
                "VALUES (%s, %s, %s) ON CONFLICT (content_hash) DO NOTHING",
                (key, prompt_version, Jsonb(result.model_dump())),
            )


def postgres_ai_cache(connection_factory) -> AIResultCache:
    return PostgresAIResultCache(connection_factory)
