import pytest
from pydantic import ValidationError

from scout.vacancy_ingestion.vacancy_description_contracts import (
    VacancyDescriptionSections,
)
from scout.vacancy_ingestion.vacancy_description_preparation import (
    build_condensation_prompt,
)
from scout.vacancy_ingestion.vacancy_description_renderer import (
    render_condensed_description,
)

from scout.vacancy_ingestion.vacancy_description_preparation import (
    build_condensation_prompt,
)
from scout.vacancy_ingestion.vacancy_description_renderer import (
    render_condensed_description,
)

    VacancyDescriptionSections,
)
from scout.vacancy_ingestion.vacancy_description_renderer import (
    render_condensed_description,
)
from scout.vacancy_ingestion.vacancy_description_preparation import (
    build_condensation_prompt,
)


def test_renderer_outputs_only_three_candidate_sections():
    sections = VacancyDescriptionSections(
        requirements=["3+ years of C# experience"],
        preferred_qualifications=["Azure experience"],
        benefits=["Medical aid"],
    )
    result = render_condensed_description(sections)
    assert "<h3>Main requirements</h3>" in result
    assert "<h3>Nice-to-have requirements</h3>" in result
    assert "<h3>Benefits</h3>" in result
    assert "Responsibilities" not in result
    assert "Overview" not in result


def test_renderer_escapes_untrusted_source_text():
    sections = VacancyDescriptionSections(requirements=["C# <script>alert(1)</script>"])
    result = render_condensed_description(sections)
    assert "<script>" not in result
    assert "&lt;script&gt;" in result


def test_empty_condensation_is_rejected():
    with pytest.raises(ValidationError):
        VacancyDescriptionSections()


def test_unexpected_output_fields_are_rejected():
    with pytest.raises(ValidationError):
        VacancyDescriptionSections(
            requirements=["Degree"],
            overview="invented extra section",
        )


def test_prompt_stays_within_configured_character_limit():
    prompt = build_condensation_prompt("A" * 5000, 1000)
    assert len(prompt) <= 1000
    assert "[Middle content omitted]" in prompt
