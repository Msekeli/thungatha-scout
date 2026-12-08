import re
from dataclasses import dataclass
from typing import Literal

from scout.geography.location_resolution_rules import (
    contains_remote,
    explicit_provinces,
    has_foreign_country,
    match_place,
    normalize_location,
)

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


def resolve_location(
    raw_text: str | None, references: list[LocationReference]
) -> LocationDecision:
    if not raw_text or not raw_text.strip():
        return _decision(raw_text, "unresolved", "missing_location")
    parts = [part.strip() for part in re.split(r"[|;\n]+", raw_text) if part.strip()]
    if any(contains_remote(part) for part in parts):
        return _decision(raw_text, "excluded_remote", "explicit_remote")
    matches: dict[int, LocationReference] = {}
    ambiguous = False
    for part in parts:
        if normalize_location(part) in {
            "south africa",
            "za",
            "zaf",
        } | explicit_provinces(part):
            continue
        found = match_place(part, references)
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
    if has_foreign_country(parts):
        return _decision(raw_text, "rejected_international", "foreign_country")
    return _decision(raw_text, "unresolved", "no_exact_reference_match")


def _decision(
    raw: str | None, status: ResolutionStatus, reason: str
) -> LocationDecision:
    return LocationDecision(raw, status, (), (reason,))
