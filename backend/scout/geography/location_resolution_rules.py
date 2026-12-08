import re
import unicodedata
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scout.geography.location_resolution import LocationReference


def normalize_location(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", folded.casefold()).strip()


def match_place(part: str, references: list["LocationReference"]) -> list:
    text = normalize_location(part)
    found = [
        item
        for item in references
        if re.search(rf"(^| ){re.escape(normalize_location(item.name))}( |$)", text)
    ]
    provinces = explicit_provinces(part)
    if provinces:
        narrowed = [
            item for item in found if item.province_name.casefold() in provinces
        ]
        return narrowed or found
    return found


def explicit_provinces(part: str) -> set[str]:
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


def contains_remote(value: str) -> bool:
    return bool(re.search(r"\b(remote|fully remote|work from anywhere)\b", value, re.I))


def has_foreign_country(parts: list[str]) -> bool:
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
