import re

PROMPT_VERSION = "vacancy-condensed-v2"
HEADINGS = (
    "responsibilities",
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
    "Each item must be an object with concise text and an exact evidence quote copied "
    "verbatim from the employer description. Never create a bullet without a quote. "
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
    headings = sum(
        bool(re.search(rf"\b{item}\b", text, re.IGNORECASE)) for item in HEADINGS
    )
    return len(text) >= 500 and headings < 2


def build_condensation_prompt(description: str, max_characters: int) -> str:
    prefix = PROMPT_PREFIX[:max_characters]
    source_limit = max(0, max_characters - len(prefix))
    if len(description) > source_limit:
        marker = "\n[Middle content omitted]\n"
        retained = max(0, source_limit - len(marker))
        head = (retained + 1) // 2
        tail = retained - head
        description = (
            description[:head] + marker + description[-tail:]
            if tail and source_limit >= len(marker)
            else description[:source_limit]
        )
    return prefix + description
