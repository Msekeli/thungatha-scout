from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb


class EmployerSourceActivationOperations:
    def activate_after_validation(
        self,
        employer_id: UUID,
        source_id: UUID,
        evidence_note: str,
    ) -> dict[str, Any] | None:
        source = self._connection.execute(
            "SELECT id FROM employer_sources WHERE id = %s "
            "AND employer_id = %s FOR UPDATE",
            (source_id, employer_id),
        ).fetchone()
        if source is None:
            return None
        validated = self._connection.execute(
            "SELECT EXISTS (SELECT 1 FROM extraction_runs "
            "WHERE source_id = %s AND complete = TRUE "
            "AND outcome IN ('success', 'empty')) AS validated",
            (source_id,),
        ).fetchone()["validated"]
        if not validated:
            raise ValueError(
                "Run a complete successful source validation before activation."
            )
        evidence = Jsonb(
            [
                {
                    "type": "administrator_confirmation",
                    "note": evidence_note,
                }
            ]
        )
        self._connection.execute(
            "UPDATE employers SET status = 'approved', "
            "identity_evidence = identity_evidence || %s, "
            "location_evidence = location_evidence || %s, updated_at = NOW() "
            "WHERE id = %s",
            (evidence, evidence, employer_id),
        )
        return self._connection.execute(
            "UPDATE employer_sources SET status = 'verified', "
            "permission_status = 'allowed', "
            "relationship_evidence = relationship_evidence || %s, "
            "verified_at = NOW(), updated_at = NOW() "
            "WHERE id = %s AND employer_id = %s RETURNING *",
            (evidence, source_id, employer_id),
        ).fetchone()
