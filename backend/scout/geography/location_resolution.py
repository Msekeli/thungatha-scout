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
    parts = [part.strip() for part in re.split(r"[|;\\n]+", raw_text) if part.strip()]
    components = tuple(_resolve_part(part, references) for part in parts)
    resolved = {
        item
        for part in components
        if part.status == "resolved"
        for item in part.geoname_ids
    }
    ambiguous = any(part.status == "ambiguous" for part in components)
    if resolved:
        status: ResolutionStatus = "resolved"
    elif ambiguous:
        status = "ambiguous"
    elif all(part.status == "excluded_remote" for part in components):
        status = "excluded_remote"
    elif any(part.status == "rejected_international" for part in components):
        status = "rejected_international"
    else:
        status = "unresolved"
    reasons = tuple(
        dict.fromkeys(reason for part in components for reason in part.evidence)
    )
    return LocationDecision(
        raw_text, status, tuple(sorted(resolved)), reasons, components
    )


def _resolve_part(part: str, references: list[LocationReference]) -> LocationComponent:
    if contains_remote(part):
        return LocationComponent(part, "excluded_remote", (), ("explicit_remote",))
    if normalize_location(part) in {"south africa", "za", "zaf"} | explicit_provinces(
        part
    ):
        return LocationComponent(
            part, "unresolved", (), ("insufficient_location_detail",)
        )
    found = match_place(part, references)
    if len(found) > 1:
        return LocationComponent(
            part,
            "ambiguous",
            tuple(sorted(x.geoname_id for x in found)),
            ("name_collision",),
        )
    if found:
        return LocationComponent(
            part, "resolved", (found[0].geoname_id,), ("exact_canonical_name",)
        )
    if has_foreign_country([part]):
        return LocationComponent(
            part, "rejected_international", (), ("foreign_country",)
        )
    return LocationComponent(part, "unresolved", (), ("no_exact_reference_match",))


def _decision(
    raw: str | None, status: ResolutionStatus, reason: str
) -> LocationDecision:
    return LocationDecision(raw, status, (), (reason,))
