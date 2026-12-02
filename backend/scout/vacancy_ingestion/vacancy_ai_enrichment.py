import logging
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from scout.ai.ai_cache_keys import build_ai_cache_key
from scout.ai.postgres_ai_cache import postgres_ai_cache
from scout.ai.provider_registry import enabled_provider_names
from scout.settings import get_settings
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.vacancy_description_ai_provider import request_sections
from scout.vacancy_ingestion.vacancy_description_evidence import (
    validate_source_evidence,
)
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
        "vacancy-description-sections-v2",
        description,
    )
    cache = postgres_ai_cache(
        connection_factory, getattr(settings, "ai_cache_max_entries", 10000)
    )
    try:
        cached = cache.get(digest, VacancyDescriptionSections)
        if cached:
            validate_source_evidence(cached, description)
            logger.debug("vacancy_ai_cache_hit")
            return render_condensed_description(cached)
        logger.debug("vacancy_ai_cache_miss")
    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Vacancy description cache lookup failed (%s).",
            type(error).__name__,
        )
    prompt = build_condensation_prompt(description, settings.ai_max_input_characters)
    try:
        sections = request_sections(prompt, settings, VacancyDescriptionSections)
        validate_source_evidence(sections, description)
    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Vacancy description enrichment failed; retaining source text (%s).",
            type(error).__name__,
        )
        return description
    try:
        cache.set(digest, PROMPT_VERSION, sections)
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
