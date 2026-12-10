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
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class LocationComponent:
    raw_text: str
    status: ResolutionStatus
    geoname_ids: tuple[int, ...]
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class LocationDecision:
    raw_text: str | None
    status: ResolutionStatus
    geoname_ids: tuple[int, ...]
    evidence: tuple[str, ...]
    components: tuple[LocationComponent, ...] = ()


def resolve_location(
    raw_text: str | None, references: list[LocationReference]
) -> LocationDecision:
    if not raw_text or not raw_text.strip():
        return _decision(raw_text, "unresolved", "missing_location")
    parts = [p.strip() for p in re.split(r"[|;\n]+", raw_text) if p.strip()]
    components = tuple(_resolve_part(p, references) for p in parts)
    resolved = {
        i for part in components if part.status == "resolved" for i in part.geoname_ids
    }
    ambiguous = any(part.status == "ambiguous" for part in components)
    status = _overall_status(components, resolved, ambiguous)
    reasons = tuple(dict.fromkeys(r for part in components for r in part.evidence))
    return LocationDecision(
        raw_text, status, tuple(sorted(resolved)), reasons, components
    )


def _overall_status(components, resolved, ambiguous) -> ResolutionStatus:
    if resolved:
        return "resolved"
    if ambiguous:
        return "ambiguous"
    if components and all(p.status == "excluded_remote" for p in components):
        return "excluded_remote"
    if any(p.status == "rejected_international" for p in components):
        return "rejected_international"
    return "unresolved"


def _resolve_part(part: str, references: list[LocationReference]) -> LocationComponent:
    if normalize_location(part) in {"south africa", "za", "zaf"} | explicit_provinces(
        part
    ):
        return LocationComponent(
            part, "unresolved", (), ("insufficient_location_detail",)
        )
    found = match_place(part, references)
    if contains_remote(part) and not found:
        return LocationComponent(part, "excluded_remote", (), ("explicit_remote",))
    ids = tuple(sorted({item.geoname_id for item, _ in found}))
    if len(ids) > 1:
        return LocationComponent(part, "ambiguous", ids, ("name_collision",))
    if found:
        method = found[0][1]
        return LocationComponent(part, "resolved", ids, (method,))
    if has_foreign_country([part]):
        return LocationComponent(
            part, "rejected_international", (), ("foreign_country",)
        )
    return LocationComponent(part, "unresolved", (), ("no_exact_reference_match",))


def _decision(raw, status, reason):
    return LocationDecision(raw, status, (), (reason,))
