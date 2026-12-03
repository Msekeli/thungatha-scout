from uuid import UUID

from psycopg.connection import Connection

from scout.persistence.database_connection import get_database_connection
from scout.persistence.employer_source_repository import EmployerSourceRepository


class EmployerSourceActivationService:
    def __init__(self) -> None:
        self._connection_factory = get_database_connection

    def activate(
        self, employer_id: UUID, source_id: UUID, evidence_note: str
    ) -> dict | None:
        with self._connection_factory() as connection, connection.transaction():
            return EmployerSourceRepository(connection).activate_after_validation(
                employer_id, source_id, evidence_note
            )
