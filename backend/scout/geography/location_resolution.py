import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

ResolutionStatus = Literal[
    "resolved", "ambiguous", "unresolved", "excluded_remote", "rejected_international"
]


@dataclass(frozen=True)
class LocationReference:
    geoname_id: int
    name: str
    province_name: str


@dataclass(frozen=True)
class LocationDecision:
    raw_text: str | None
    status: ResolutionStatus
    geoname_ids: tuple[int, ...]
    evidence: tuple[str, ...]


def normalize_location(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", folded.casefold()).strip()


def resolve_location(
    raw_text: str | None, references: list[LocationReference]
) -> LocationDecision:
    if not raw_text or not raw_text.strip():
        return _decision(raw_text, "unresolved", "missing_location")
    parts = [part.strip() for part in re.split(r"[|;\n]+", raw_text) if part.strip()]
    if any(_contains_remote(part) for part in parts):
        return _decision(raw_text, "excluded_remote", "explicit_remote")
    matches: dict[int, LocationReference] = {}
    ambiguous = False
    for part in parts:
        if normalize_location(part) in {
            "south africa",
            "za",
            "zaf",
        } | _explicit_provinces(part):
            continue
        found = _match_part(part, references)
        if len(found) > 1:
            provinces = _explicit_provinces(part)
            narrowed = [
                item for item in found if item.province_name.casefold() in provinces
            ]
            found = narrowed if narrowed else found
        ambiguous = ambiguous or len(found) > 1
        matches.update({item.geoname_id: item for item in found})
    if ambiguous:
        return LocationDecision(
            raw_text, "ambiguous", tuple(sorted(matches)), ("name_collision",)
        )
    if matches:
        return LocationDecision(
            raw_text, "resolved", tuple(sorted(matches)), ("exact_canonical_name",)
        )
    if _has_foreign_country(parts):
        return _decision(raw_text, "rejected_international", "foreign_country")
    return _decision(raw_text, "unresolved", "no_exact_reference_match")


def _match_part(
    part: str, references: list[LocationReference]
) -> list[LocationReference]:
    text = normalize_location(part)
    found = [
        item
        for item in references
        if re.search(rf"(^| ){re.escape(normalize_location(item.name))}( |$)", text)
    ]
    provinces = _explicit_provinces(part)
    if provinces:
        narrowed = [
            item for item in found if item.province_name.casefold() in provinces
        ]
        return narrowed or found
    return found


def _explicit_provinces(part: str) -> set[str]:
    text = normalize_location(part)
    names = (
        "western cape",
        "gauteng",
        "eastern cape",
        "northern cape",
        "kwazulu natal",
        "free state",
        "north west",
        "limpopo",
        "mpumalanga",
    )
    return {name for name in names if re.search(rf"(^| ){name}( |$)", text)}


def _contains_remote(value: str) -> bool:
    return bool(re.search(r"\b(remote|fully remote|work from anywhere)\b", value, re.I))


def _has_foreign_country(parts: list[str]) -> bool:
    countries = {
        "united kingdom",
        "uk",
        "usa",
        "united states",
        "canada",
        "australia",
        "new zealand",
        "india",
        "ireland",
        "germany",
        "france",
        "netherlands",
        "singapore",
        "kenya",
        "nigeria",
        "zimbabwe",
    }
    return any(
        any(normalize_location(part).endswith(country) for country in countries)
        for part in parts
    )


def _decision(
    raw: str | None, status: ResolutionStatus, reason: str
) -> LocationDecision:
    return LocationDecision(raw, status, (), (reason,))
