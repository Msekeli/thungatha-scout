from collections.abc import Callable
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.employers.employer_contracts import (
    EmployerBrandingUpdate,
    EmployerCreate,
    EmployerSourceCreate,
    EmployerUpdate,
)
from scout.employers.employer_source_mapper import source_create_values
from scout.persistence.database_connection import get_database_connection
from scout.persistence.employer_repository import EmployerRepository
from scout.persistence.employer_source_repository import EmployerSourceRepository


class EmployerService:
    def __init__(
        self, connection_factory: Callable[[], Connection] | None = None
    ) -> None:
        self._connection_factory = connection_factory or get_database_connection

    def create_employer(self, payload: EmployerCreate) -> dict[str, Any]:
        values = payload.model_dump()
        for key in ("website_url", "logo_url", "logo_source_url"):
            if values[key] is not None:
                values[key] = str(values[key])
        with self._connection_factory() as connection, connection.transaction():
            return EmployerRepository(connection).create(values)

    def list_employers(self, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        with self._connection_factory() as connection:
            return EmployerRepository(connection).list_all(limit=limit, offset=offset)

    def get_employer(self, employer_id: UUID) -> dict[str, Any] | None:
        with self._connection_factory() as connection:
            return EmployerRepository(connection).get_by_id(employer_id)

    def update_details(
        self, employer_id: UUID, payload: EmployerUpdate
    ) -> dict[str, Any] | None:
        values = payload.model_dump()
        if values["website_url"] is not None:
            values["website_url"] = str(values["website_url"])
        with self._connection_factory() as connection, connection.transaction():
            return EmployerRepository(connection).update_details(employer_id, values)

    def delete_employer(self, employer_id: UUID) -> bool:
        with self._connection_factory() as connection, connection.transaction():
            return EmployerRepository(connection).delete(employer_id)

    def update_branding(
        self, employer_id: UUID, payload: EmployerBrandingUpdate
    ) -> dict[str, Any] | None:
        values = payload.model_dump()
        for key in ("logo_url", "logo_source_url"):
            if values[key] is not None:
                values[key] = str(values[key])
        with self._connection_factory() as connection, connection.transaction():
            return EmployerRepository(connection).update_branding(
                employer_id,
                values["logo_url"],
                values["logo_source_url"],
                values["logo_type"],
            )

    def update_branding_if_unusable(
        self,
        employer_id: UUID,
        expected_logo_url: str | None,
        logo_url: str,
        logo_source_url: str,
        logo_type: str,
    ) -> dict[str, Any] | None:
        with self._connection_factory() as connection, connection.transaction():
            return EmployerRepository(connection).update_branding_if_unusable(
                employer_id, expected_logo_url, logo_url, logo_source_url, logo_type
            )

    def create_source(self, payload: EmployerSourceCreate) -> dict[str, Any]:
        values = source_create_values(payload)
        with self._connection_factory() as connection, connection.transaction():
            return EmployerSourceRepository(connection).create(values)

    def activate_source(
        self, employer_id: UUID, source_id: UUID, evidence_note: str
    ) -> dict[str, Any] | None:
        with self._connection_factory() as connection, connection.transaction():
            return EmployerSourceRepository(connection).activate_after_validation(
                employer_id, source_id, evidence_note
            )

    def list_sources(self, employer_id: UUID) -> list[dict[str, Any]]:
        with self._connection_factory() as connection:
            return EmployerSourceRepository(connection).list_for_employer(employer_id)

    def list_all_sources(self) -> list[dict[str, Any]]:
        with self._connection_factory() as connection:
            return EmployerSourceRepository(connection).list_all()
