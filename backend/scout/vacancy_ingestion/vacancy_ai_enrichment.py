import logging
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from psycopg.types.json import Jsonb

from scout.ai.ai_cache_keys import build_ai_cache_key
from scout.ai.provider_registry import enabled_provider_names
from scout.settings import get_settings
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.vacancy_description_ai_provider import request_sections
from scout.vacancy_ingestion.vacancy_description_contracts import (
    VacancyDescriptionSections,
)
from scout.vacancy_ingestion.vacancy_description_preparation import (
    PROMPT_VERSION,
    build_condensation_prompt,
    needs_enrichment,
)
from scout.vacancy_ingestion.vacancy_description_renderer import (
    render_condensed_description,
)

logger = logging.getLogger(__name__)


def enrich_description(connection_factory, description: str) -> str:
    settings = get_settings()
    if not enabled_provider_names(settings) or not needs_enrichment(description):
        return description
    digest = build_ai_cache_key(
        "vacancy-description",
        PROMPT_VERSION,
        "vacancy-description-sections-v1",
        description,
    )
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
    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Vacancy description cache lookup failed (%s).",
            type(error).__name__,
        )
    prompt = build_condensation_prompt(description, settings.ai_max_input_characters)
    try:
        sections = request_sections(prompt, settings, VacancyDescriptionSections)
    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Vacancy description enrichment failed; retaining source text (%s).",
            type(error).__name__,
        )
        return description
    try:
        with connection_factory() as connection, connection.transaction():
            connection.execute(
                "INSERT INTO ai_enrichment_cache "
                "(content_hash, prompt_version, structured_content) "
                "VALUES (%s, %s, %s) ON CONFLICT (content_hash) DO NOTHING",
                (digest, PROMPT_VERSION, Jsonb(sections.model_dump())),
            )
    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Vacancy description cache write failed (%s).",
            type(error).__name__,
        )
    return render_condensed_description(sections)


def _enrich_one(connection_factory, vacancy: NormalizedVacancy) -> NormalizedVacancy:
    description = enrich_description(connection_factory, vacancy.description or "")
    if description == vacancy.description:
        return vacancy
    return replace(vacancy, description=description)


def enrich_vacancies(
    connection_factory, vacancies: Sequence[NormalizedVacancy]
) -> list[NormalizedVacancy]:
    if not vacancies:
        return []
    settings = get_settings()
    if not enabled_provider_names(settings):
        return list(vacancies)
    workers = min(getattr(settings, "ai_max_concurrency", 1), len(vacancies))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(
            executor.map(
                lambda vacancy: _enrich_one(connection_factory, vacancy), vacancies
            )
        )
