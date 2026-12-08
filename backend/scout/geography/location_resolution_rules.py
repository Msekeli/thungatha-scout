import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scout.geography.location_resolution import LocationReference

_COUNTRIES_PATH = Path(__file__).with_name("iso-country-data.tsv")


def normalize_location(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    spaced = "".join(
        " " if unicodedata.category(char).startswith("P") else char
        for char in decomposed
    )
    folded = spaced.encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", folded.casefold()).strip()


@lru_cache(maxsize=1)
def _country_reference() -> tuple[set[str], set[str]]:
    rows = _COUNTRIES_PATH.read_text(encoding="utf-8").splitlines()
    countries = [line.split("\t", 1) for line in rows if "\t" in line]
    names = {normalize_location(name) for code, name in countries if code != "ZAF"}
    codes = {code for code, _ in countries if code != "ZAF"}
    return names, codes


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
    names, codes = _country_reference()
    for part in parts:
        normalized = normalize_location(part)
        if any(normalized.endswith(name) for name in names):
            return True
        found_codes = re.findall(r"(?:^|[,\s])([A-Z]{3})(?:$|[,\s])", part)
        if any(code in codes for code in found_codes):
            return True
        if re.search(r"(?:^|[,\s])(?:US|UK)(?:$|[,\s])", part, re.I):
            return True
    return False
