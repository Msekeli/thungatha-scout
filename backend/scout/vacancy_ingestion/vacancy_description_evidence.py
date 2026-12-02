import re
from html import unescape

from scout.vacancy_ingestion.vacancy_description_contracts import (
    VacancyDescriptionSections,
)


def _normalized_text(value: str) -> str:
    plain = unescape(re.sub(r"<[^>]+>", " ", value))
    return " ".join(plain.casefold().split())


def validate_source_evidence(
    sections: VacancyDescriptionSections, source_description: str
) -> None:
    source = _normalized_text(source_description)
    bullets = (
        *sections.requirements,
        *sections.preferred_qualifications,
        *sections.benefits,
    )
    for bullet in bullets:
        evidence = _normalized_text(bullet.evidence)
        if len(evidence) < 8 or evidence not in source:
            raise ValueError("AI bullet evidence is not present in source description")
