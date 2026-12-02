import hashlib
import json
import re
from html import escape

from psycopg.types.json import Jsonb

from scout.settings import get_settings

PROMPT_VERSION = "vacancy-sections-v1"
HEADINGS = ("responsibilities", "requirements", "qualifications", "skills", "benefits")


def needs_enrichment(description: str) -> bool:
    text = re.sub(r"<[^>]+>", " ", description).strip()
    headings = sum(bool(re.search(rf"\b{item}\b", text, re.I)) for item in HEADINGS)
    return len(text) >= 500 and headings < 2


def _render(data: dict) -> str:
    sections = [
        ("Overview", data.get("overview", "")),
        ("Responsibilities", data.get("responsibilities", [])),
        ("Requirements", data.get("requirements", [])),
        ("Preferred qualifications", data.get("preferred_qualifications", [])),
        ("Benefits", data.get("benefits", [])),
    ]
    output = []
    for heading, value in sections:
        items = value if isinstance(value, list) else ([value] if value else [])
        if items:
            output.append(f"<h3>{heading}</h3>")
            output.append(
                "<ul>" + "".join(f"<li>{escape(str(x))}</li>" for x in items) + "</ul>"
            )
    return "".join(output)


def _request(provider: str, prompt: str, settings) -> dict:
    if provider == "groq":
        from groq import Groq

        response = Groq(
            api_key=settings.groq_api_key.get_secret_value(),
            timeout=settings.ai_timeout_seconds,
        ).chat.completions.create(
            model=settings.groq_model,
            temperature=0,
            max_tokens=settings.ai_max_output_tokens,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.choices[0].message.content or "{}"
    else:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(timeout=settings.ai_timeout_seconds * 1000),
        )
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                max_output_tokens=settings.ai_max_output_tokens,
                temperature=0,
            ),
        )
        raw = response.text or "{}"
    data = json.loads(raw)
    fields = (
        "overview",
        "responsibilities",
        "requirements",
        "preferred_qualifications",
        "benefits",
    )
    if not isinstance(data, dict) or not any(data.get(field) for field in fields):
        raise ValueError("Empty vacancy enrichment response")
    if not isinstance(data.get("overview", ""), str):
        raise ValueError("Invalid vacancy overview")
    if any(not isinstance(data.get(field, []), list) for field in fields[1:]):
        raise ValueError("Invalid vacancy section")
    return data


def _retryable(error: Exception) -> bool:
    status = getattr(error, "status_code", None) or getattr(error, "code", None)
    return isinstance(error, (TimeoutError, ConnectionError)) or status in {
        408,
        409,
        425,
        429,
        500,
        502,
        503,
        504,
    }


def enrich_description(connection, description: str) -> str:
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
        with connection.transaction():
            cached = connection.execute(
                "SELECT structured_content FROM ai_enrichment_cache WHERE content_hash = %s",
                (digest,),
            ).fetchone()
        if cached:
            return _render(cached["structured_content"])
    except Exception:
        cached = None
    prompt = (
        "Structure this job description using only its facts. Do not infer or invent. "
        "Return JSON with overview (string), responsibilities, requirements, "
        "preferred_qualifications and benefits (arrays of strings). Empty when absent. "
        "Source description:\\n" + description[: settings.ai_max_input_characters]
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
            data = _request(provider, prompt, settings)
            try:
                with connection.transaction():
                    connection.execute(
                        "INSERT INTO ai_enrichment_cache (content_hash, prompt_version, structured_content) "
                        "VALUES (%s, %s, %s) ON CONFLICT (content_hash) DO NOTHING",
                        (digest, PROMPT_VERSION, Jsonb(data)),
                    )
            except Exception:
                pass
            return _render(data)
        except Exception as error:
            if not _retryable(error):
                break
    return description
