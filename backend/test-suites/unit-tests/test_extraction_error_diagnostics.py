import pytest

from scout.vacancy_ingestion.extraction_error_diagnostics import (
    safe_exception_detail,
)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (
            AttributeError("'NoneType' object has no attribute 'id'"),
            "AttributeError: 'NoneType' object has no attribute 'id'",
        ),
        (
            RuntimeError("GET https://host.test/jobs?token=secret&id=4"),
            "RuntimeError: GET https://host.test/jobs?token=[REDACTED]&id=[REDACTED]",
        ),
        (
            RuntimeError("Authorization: Bearer abc123"),
            "RuntimeError: Authorization: Bearer [REDACTED]",
        ),
    ],
)
def test_safe_exception_detail_preserves_cause_and_redacts_secrets(error, expected):
    assert safe_exception_detail(error) == expected


def test_safe_exception_detail_is_bounded():
    assert len(safe_exception_detail(RuntimeError("x" * 2000))) == 1000
