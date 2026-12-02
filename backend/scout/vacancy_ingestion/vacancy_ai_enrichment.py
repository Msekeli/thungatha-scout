import hashlib
import re
from collections.abc import Sequence
from dataclasses import replace

from psycopg.types.json import Jsonb

from scout.ai.provider_registry import enabled_provider_names
from scout.ai.vacancy_description_provider import request_sections
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.vacancy_description_contracts import (
    VacancyDescriptionSections,
)
from scout.vacancy_ingestion.vacancy_description_renderer import (
    render_condensed_description,
)
from scout.settings import get_settings

PROMPT_VERSION = "vacancy-condensed-v2"
HEADINGS = (
    "requirements",
    "qualifications",
    "skills",
    "experience",
    "benefits",
    "preferred qualifications",
    "nice to have",
)
PROMPT_PREFIX = (
    "Condense this employer job description for a job seeker. Return JSON with "
    "exactly three array fields: requirements, preferred_qualifications, benefits. "
    "Requirements are mandatory: education, qualifications, years of experience, "
    "skills, technologies, certifications and licences. Preferred qualifications "
    "are explicitly optional or nice-to-have. Benefits include only explicit pay, "
    "leave, medical aid, retirement, bonus, flexibility or development benefits. "
    "Exclude company history, marketing, introductions, responsibilities, repeated "
    "text and application instructions. Never infer, upgrade preferences to "
    "requirements, or invent facts. Use empty arrays when a section is absent.\n"
    "Employer description:\n"
)


def needs_enrichment(description: str) -> bool:
    text = re.sub(r"<[^>]+>", " ", description).strip()
    headings = sum(bool(re.search(rf"\b{item}\b", text, re.I)) for item in HEADINGS)
    return len(text) >= 500 and headings < 2


def _bounded_source(description: str, limit: int) -> str:
    if len(description) <= limit:
        return description
    half = limit // 2
    return description[:half] + "\n[Middle content omitted]\n" + description[-half:]


def enrich_description(connection_factory, description: str) -> str:
    settings = get_settings()
    if not enabled_provider_names(settings) or not needs_enrichment(description):
        return description
    digest = hashlib.sha256((PROMPT_VERSION + description).encode()).hexdigest()
    try:
        with connection_factory() as connection, connection.transaction():
            cached = connection.execute(
                "SELECT structured_content FROM ai_enrichment_cache WHERE content_hash = %s",
                (digest,),
            ).fetchone()
        if cached:
            sections = VacancyDescriptionSections.model_validate(
                cached["structured_content"]
            )
            return render_condensed_description(sections)
    except Exception:
        pass
    source_limit = max(1, settings.ai_max_input_characters - len(PROMPT_PREFIX))
    prompt = PROMPT_PREFIX + _bounded_source(description, source_limit)
    try:
        sections = request_sections(prompt, settings, VacancyDescriptionSections)
    except Exception:
        return description
    try:
        with connection_factory() as connection, connection.transaction():
            connection.execute(
                "INSERT INTO ai_enrichment_cache "
                "(content_hash, prompt_version, structured_content) "
                "VALUES (%s, %s, %s) ON CONFLICT (content_hash) DO NOTHING",
                (digest, PROMPT_VERSION, Jsonb(sections.model_dump())),
            )
    except Exception:
        pass
    return render_condensed_description(sections)


def enrich_vacancies(
    connection_factory, vacancies: Sequence[NormalizedVacancy]
) -> list[NormalizedVacancy]:
    enriched = []
    for vacancy in vacancies:
        description = enrich_description(connection_factory, vacancy.description or "")
        enriched.append(
            replace(vacancy, description=description)
            if description != vacancy.description
            else vacancy
        )
    return enriched
