import json
from html import escape


def render_sections(data: dict) -> str:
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
                "<ul>"
                + "".join(f"<li>{escape(str(item))}</li>" for item in items)
                + "</ul>"
            )
    return "".join(output)


def request_sections(provider: str, prompt: str, settings) -> dict:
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


def retryable_provider_error(error: Exception) -> bool:
    status = getattr(error, "status_code", None) or getattr(error, "code", None)
    try:
        status = int(status)
    except (TypeError, ValueError):
        status = None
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
