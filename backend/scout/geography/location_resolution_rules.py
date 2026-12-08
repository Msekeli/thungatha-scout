import re
import unicodedata
from typing import TYPE_CHECKING

import pycountry

if TYPE_CHECKING:
    from scout.geography.location_resolution import LocationReference


def normalize_location(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", folded.casefold()).strip()


def match_place(part: str, references: list["LocationReference"]) -> list:
    text = normalize_location(part)
    found = []
    for item in references:
        names = [(item.name, "exact_canonical_name")]
        names.extend((alias, "exact_alias") for alias in item.aliases)
        method = next((kind for name, kind in names if _contains(text, name)), None)
        if method:
            found.append((item, method))
    provinces = explicit_provinces(part)
    if provinces:
        found = [
            (item, method)
            for item, method in found
            if normalize_location(item.province_name) in provinces
        ]
    return found


def _contains(text: str, name: str) -> bool:
    normalized = normalize_location(name)
    return bool(normalized and re.search(rf"(^| ){re.escape(normalized)}( |$)", text))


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
    return bool(
        re.search(r"\b(remote|remotely|fully remote|work from anywhere)\b", value, re.I)
    )


def has_foreign_country(parts: list[str]) -> bool:
    countries = tuple(pycountry.countries)
    for part in parts:
        normalized = normalize_location(part)
        for country in countries:
            if country.alpha_2 == "ZA":
                continue
            names = (
                country.name,
                getattr(country, "official_name", ""),
                getattr(country, "common_name", ""),
            )
            if any(
                name and normalized.endswith(normalize_location(name)) for name in names
            ):
                return True
        if re.search(r"(?:^|[,\s])(?:UK|USA|U\.S\.|GB|GBR)(?:$|[,\s])", part):
            return True
        codes = re.findall(r"(?:^|[,\s])([A-Z]{2,3})(?:$|[,\s])", part)
        if any(
            code not in {"ZA", "ZAF"}
            and (
                pycountry.countries.get(alpha_2=code)
                or pycountry.countries.get(alpha_3=code)
            )
            for code in codes
        ):
            return True
    return False
