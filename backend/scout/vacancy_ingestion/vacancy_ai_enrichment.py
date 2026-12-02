import hashlib
import re
from collections.abc import Sequence
from dataclasses import replace

from psycopg.types.json import Jsonb

from scout.ai.vacancy_description_provider import (
    render_sections,
    request_sections,
    retryable_provider_error,
)
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.settings import get_settings

PROMPT_VERSION = "vacancy-sections-v1"
HEADINGS = ("responsibilities", "requirements", "qualifications", "skills", "benefits")


def needs_enrichment(description: str) -> bool:
    text = re.sub(r"<[^>]+>", " ", description).strip()
    headings = sum(bool(re.search(rf"\b{item}\b", text, re.I)) for item in HEADINGS)
    return len(text) >= 500 and headings < 2


def enrich_description(connection_factory, description: str) -> str:
    settings = get_settings()
    enabled = {
        item.strip()
        for item in settings.ai_enabled_providers.split(",")
        if item.strip()
    }
    if settings.gemini_enabled:
        enabled.add("gemini")
    if settings.groq_enabled:
        enabled.add("groq")
    if not (settings.ai_enabled or enabled) or not needs_enrichment(description):
        return description
    digest = hashlib.sha256((PROMPT_VERSION + description).encode()).hexdigest()
    try:
        with connection_factory() as connection, connection.transaction():
            cached = connection.execute(
                "SELECT structured_content FROM ai_enrichment_cache WHERE content_hash = %s",
                (digest,),
            ).fetchone()
        if cached:
            return render_sections(cached["structured_content"])
    except Exception:
        pass
    prompt = (
        "Structure this job description using only its facts. Do not infer or invent. "
        "Return JSON with overview (string), responsibilities, requirements, "
        "preferred_qualifications and benefits (arrays of strings). Empty when absent. "
        "Source description:\n" + description[: settings.ai_max_input_characters]
    )
    providers = [settings.ai_primary_provider]
    if settings.ai_fallback_enabled:
        providers.append("groq" if providers[0] == "gemini" else "gemini")
    if enabled:
        providers = [provider for provider in providers if provider in enabled]
    for provider in providers:
        key = settings.groq_api_key if provider == "groq" else settings.gemini_api_key
        model = settings.groq_model if provider == "groq" else settings.gemini_model
        if not key or not model:
            continue
        try:
            data = request_sections(provider, prompt, settings)
            try:
                with connection_factory() as connection, connection.transaction():
                    connection.execute(
                        "INSERT INTO ai_enrichment_cache "
                        "(content_hash, prompt_version, structured_content) "
                        "VALUES (%s, %s, %s) ON CONFLICT (content_hash) DO NOTHING",
                        (digest, PROMPT_VERSION, Jsonb(data)),
                    )
            except Exception:
                pass
            return render_sections(data)
        except Exception as error:
            if not retryable_provider_error(error):
                break
    return description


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
