from uuid import uuid4

import pytest

from scout.persistence.employer_source_activation_operations import (
    EmployerSourceActivationOperations,
)


class Result:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class ActivationConnection:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.calls = []

    def execute(self, query, parameters=None):
        self.calls.append((query, parameters))
        return Result(next(self.rows))


def test_activation_requires_a_complete_successful_validation():
    connection = ActivationConnection([{"id": uuid4()}, {"validated": False}])
    operations = EmployerSourceActivationOperations()
    operations._connection = connection

    with pytest.raises(ValueError, match="complete successful source validation"):
        operations.activate_after_validation(
            uuid4(), uuid4(), "Admin confirmed source."
        )

    assert len(connection.calls) == 2


def test_activation_updates_review_states_only_after_validation():
    employer_id, source_id = uuid4(), uuid4()
    connection = ActivationConnection(
        [
            {"id": source_id},
            {"validated": True},
            {"id": employer_id},
            {"id": source_id, "status": "verified", "permission_status": "allowed"},
        ]
    )
    operations = EmployerSourceActivationOperations()
    operations._connection = connection

    result = operations.activate_after_validation(
        employer_id, source_id, "Administrator confirmed all required evidence."
    )

    assert result["status"] == "verified"
    assert result["permission_status"] == "allowed"
    assert "status = 'approved'" in connection.calls[2][0]
    assert "status = 'verified'" in connection.calls[3][0]


from scout.employers.employer_source_activation_contract import EmployerSourceActivation


def test_activation_requires_all_administrator_confirmations():
    payload = EmployerSourceActivation(
        confirm_employer_identity=True,
        confirm_cape_town_presence=True,
        confirm_official_source_relationship=True,
        confirm_source_permission=True,
        evidence_note="Administrator verified all source and employer details.",
    )

    assert payload.require_all_confirmations().startswith("Administrator verified")


def test_activation_rejects_missing_confirmation():
    payload = EmployerSourceActivation(
        confirm_employer_identity=True,
        confirm_cape_town_presence=True,
        confirm_official_source_relationship=False,
        confirm_source_permission=True,
        evidence_note="Administrator verified all source and employer details.",
    )

    with pytest.raises(ValueError, match="All employer and source confirmations"):
        payload.require_all_confirmations()
