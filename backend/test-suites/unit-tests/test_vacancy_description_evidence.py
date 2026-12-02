import pytest

from scout.vacancy_ingestion.vacancy_description_contracts import (
    VacancyDescriptionSections,
)
from scout.vacancy_ingestion.vacancy_description_evidence import (
    validate_source_evidence,
)


def test_accepts_verbatim_source_evidence_with_html_whitespace() -> None:
    sections = VacancyDescriptionSections(
        requirements=[
            {
                "text": "Degree in IT",
                "evidence": "Bachelor's degree in Information Technology",
            }
        ]
    )
    validate_source_evidence(
        sections,
        "<p>Bachelor's degree in Information Technology</p>",
    )


def test_rejects_evidence_not_present_in_source() -> None:
    sections = VacancyDescriptionSections(
        benefits=[{"text": "Remote work", "evidence": "Remote work is available"}]
    )
    with pytest.raises(ValueError, match="not present"):
        validate_source_evidence(sections, "The role is office-based in Cape Town.")


def test_rejects_short_evidence_quotes() -> None:
    with pytest.raises(ValueError):
        VacancyDescriptionSections(
            requirements=[{"text": "C#", "evidence": "C#"}]
        )
