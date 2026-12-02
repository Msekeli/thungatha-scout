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


def build_condensation_prompt(description: str, max_characters: int) -> str:
    source_limit = max(1, max_characters - len(PROMPT_PREFIX))
    if len(description) > source_limit:
        half = source_limit // 2
        description = (
            description[:half] + "\n[Middle content omitted]\n" + description[-half:]
        )
    return PROMPT_PREFIX + description
