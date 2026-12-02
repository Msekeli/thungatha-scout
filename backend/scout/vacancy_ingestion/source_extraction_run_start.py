from collections.abc import Callable
from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.extraction_run_repository import ExtractionRunRepository


def start_source_extraction_run(
    factory: Callable[[], Connection],
    source_id: UUID,
    batch_id: UUID | None,
    batch_source_id: UUID | None,
) -> UUID:
    with factory() as connection, connection.transaction():
        return ExtractionRunRepository(connection).create(
            source_id, batch_id, batch_source_id
        )
