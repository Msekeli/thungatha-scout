from html import escape

from scout.vacancy_ingestion.vacancy_description_contracts import (
    VacancyDescriptionSections,
)

SECTION_LABELS = (
    ("Main requirements", "requirements"),
    ("Nice-to-have requirements", "preferred_qualifications"),
    ("Benefits", "benefits"),
)


def render_condensed_description(sections: VacancyDescriptionSections) -> str:
    output = []
    for heading, field in SECTION_LABELS:
        items = getattr(sections, field)
        if not items:
            continue
        output.append(f"<h3>{heading}</h3><ul>")
        output.extend(f"<li>{escape(item.text)}</li>" for item in items)
        output.append("</ul>")
    return "".join(output)
