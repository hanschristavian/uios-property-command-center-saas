from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources
from typing import Any, NamedTuple


VALID_VERIFICATION_STATUSES = {"confirmed", "provisional"}


class AreaEntry(NamedTuple):
    kind: str
    canonical_area: str
    macro_area: str
    group_area: str | None
    micro_area: str | None
    aliases: tuple[str, ...]
    specificity: int
    verification_status: str = "confirmed"
    anchor_landmark: str = ""

    @property
    def canonical_key(self) -> str:
        return "|".join((self.kind, self.macro_area, self.group_area or "", self.micro_area or ""))


@dataclass(frozen=True)
class _AliasMatch:
    entry: AreaEntry
    alias: str
    start: int
    end: int
    exact: bool

    @property
    def span_length(self) -> int:
        return self.end - self.start

    @property
    def alias_token_count(self) -> int:
        return len(self.alias.split())


@dataclass(frozen=True)
class AreaNormalizationResult:
    raw_area: str
    canonical_area: str | None
    confidence: str
    warnings: list[str] = field(default_factory=list)
    macro_area: str | None = None
    group_area: str | None = None
    matched_alias: str | None = None
    verification_status: str | None = None
    micro_area: str | None = None
    anchor_landmark: str | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "raw_area": self.raw_area,
            "canonical_area": self.canonical_area,
            "confidence": self.confidence,
            "warnings": list(self.warnings),
            "macro_area": self.macro_area,
            "group_area": self.group_area,
            "micro_area": self.micro_area,
            "anchor_landmark": self.anchor_landmark,
            "matched_alias": self.matched_alias,
            "verification_status": self.verification_status,
        }


def _clean(text: str) -> str:
    cleaned = re.sub(r"[^0-9a-zA-Z\s]", " ", text.casefold())
    return re.sub(r"\s+", " ", cleaned).strip()


def _data_text(filename: str) -> str:
    return resources.files(__package__).joinpath("data", filename).read_text(encoding="utf-8")


def _specificity(kind: str) -> int:
    if kind == "micro":
        return 3
    if kind == "group":
        return 2
    return 1


def _dedupe_aliases(raw_aliases: list[Any], *labels: str) -> tuple[str, ...]:
    aliases: list[str] = []
    for value in [*labels, *raw_aliases]:
        if not isinstance(value, str):
            continue
        alias = _clean(value)
        if alias and alias not in aliases:
            aliases.append(alias)
    return tuple(aliases)


def _entry(kind: str, macro_area: str, group_area: str | None, micro_area: str | None, aliases: tuple[str, ...], verification_status: str = "confirmed", anchor_landmark: str = "") -> AreaEntry:
    canonical = micro_area or group_area or macro_area
    return AreaEntry(
        kind=kind,
        canonical_area=canonical,
        macro_area=macro_area,
        group_area=group_area or None,
        micro_area=micro_area or None,
        aliases=aliases,
        specificity=_specificity(kind),
        verification_status=verification_status,
        anchor_landmark=anchor_landmark,
    )


def _load_config_entries() -> tuple[AreaEntry, ...]:
    payload = json.loads(_data_text("area_aliases.json"))
    if not isinstance(payload, dict):
        raise ValueError("area_aliases.json must be a JSON object")

    entries: list[AreaEntry] = []
    for macro_area, macro_payload in payload.items():
        if not isinstance(macro_payload, dict):
            raise ValueError(f"{macro_area} payload must be a JSON object")
        entries.append(
            _entry(
                "macro",
                macro_area,
                None,
                None,
                _dedupe_aliases(list(macro_payload.get("aliases") or []), macro_area),
                "confirmed",
                str(macro_payload.get("anchor_landmark") or ""),
            )
        )
        groups_payload = macro_payload.get("__groups__", {})
        if not isinstance(groups_payload, dict):
            raise ValueError(f"{macro_area}.__groups__ must be a JSON object")
        known_groups: set[str] = set()
        for group_area, group_payload in groups_payload.items():
            if not isinstance(group_payload, dict):
                raise ValueError(f"{macro_area}.{group_area} group payload must be a JSON object")
            status = str(group_payload.get("verification_status") or "confirmed")
            if status not in VALID_VERIFICATION_STATUSES:
                raise ValueError(f"Invalid verification_status for {macro_area}.{group_area}: {status}")
            entries.append(
                _entry(
                    "group",
                    macro_area,
                    group_area,
                    None,
                    _dedupe_aliases(list(group_payload.get("aliases") or []), group_area),
                    status,
                    str(group_payload.get("anchor_landmark") or ""),
                )
            )
            known_groups.add(group_area)
        micro_payload = macro_payload.get("__micro_areas__", {})
        if not isinstance(micro_payload, dict):
            raise ValueError(f"{macro_area}.__micro_areas__ must be a JSON object")
        for micro_area, micro_config in micro_payload.items():
            if not isinstance(micro_config, dict):
                raise ValueError(f"{macro_area}.{micro_area} micro payload must be a JSON object")
            group_area = str(micro_config.get("group_area") or "")
            if group_area and group_area not in known_groups:
                raise ValueError(f"{macro_area}.{micro_area} references unknown group_area {group_area}")
            status = str(micro_config.get("verification_status") or "confirmed")
            if status not in VALID_VERIFICATION_STATUSES:
                raise ValueError(f"Invalid verification_status for {macro_area}.{micro_area}: {status}")
            entries.append(
                _entry(
                    "micro",
                    macro_area,
                    group_area or None,
                    micro_area,
                    _dedupe_aliases(list(micro_config.get("aliases") or []), micro_area),
                    status,
                    str(micro_config.get("anchor_landmark") or ""),
                )
            )
    return tuple([*entries, *_supplemental_operator_entries()])


def _supplemental_operator_entries() -> tuple[AreaEntry, ...]:
    # Ported from local UIOS behavior where possible; these aliases preserve
    # common SaaS/operator shorthand that the old strict config intentionally did
    # not expose as generated labels.
    return (
        _entry("group", "Surabaya Barat", "Pakuwon", None, ("pakuwon",), "confirmed"),
        _entry("group", "Surabaya Barat", "Citraland", None, ("citraland", "citra land"), "confirmed"),
        _entry("micro", "Surabaya Timur", "Gunung Anyar", "Gunung Anyar", ("gunawangsa", "gn anyar"), "confirmed"),
        _entry("micro", "Surabaya Timur", "Dharmahusada", "Klampis Semolo", ("klampis",), "confirmed"),
    )


@lru_cache(maxsize=1)
def _entries() -> tuple[AreaEntry, ...]:
    return _load_config_entries()


@lru_cache(maxsize=1)
def _aliases() -> dict[str, str]:
    aliases: dict[str, str] = {}
    for entry in _entries():
        for alias in entry.aliases:
            aliases.setdefault(alias, entry.canonical_area)
    return aliases


@lru_cache(maxsize=1)
def _by_canonical() -> dict[str, AreaEntry]:
    output: dict[str, AreaEntry] = {}
    for entry in _entries():
        output.setdefault(entry.canonical_area, entry)
    return output


AREA_ENTRIES: tuple[AreaEntry, ...] = _entries()
AREA_ALIASES: dict[str, str] = _aliases()
AREA_BY_CANONICAL: dict[str, AreaEntry] = _by_canonical()
MACRO_AREAS: dict[str, str] = {entry.canonical_area: entry.macro_area for entry in AREA_ENTRIES}


def _entry_for_canonical(canonical: str | None) -> AreaEntry | None:
    return AREA_BY_CANONICAL.get(canonical or "")


def _result_from_match(raw: str, match: _AliasMatch) -> AreaNormalizationResult:
    entry = match.entry
    return AreaNormalizationResult(
        raw_area=raw,
        canonical_area=entry.canonical_area,
        confidence="high" if match.exact else "medium",
        warnings=[],
        macro_area=entry.macro_area,
        group_area=entry.group_area,
        micro_area=entry.micro_area,
        anchor_landmark=entry.anchor_landmark,
        matched_alias=match.alias,
        verification_status=entry.verification_status,
    )


def _find_matches(normalized_input: str, *, exact_only: bool) -> list[_AliasMatch]:
    matches: list[_AliasMatch] = []
    for entry in AREA_ENTRIES:
        for alias in entry.aliases:
            if exact_only:
                if alias == normalized_input:
                    matches.append(_AliasMatch(entry, alias, 0, len(alias), True))
                continue
            pattern = re.compile(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])")
            for match in pattern.finditer(normalized_input):
                matches.append(_AliasMatch(entry, alias, match.start(), match.end(), match.start() == 0 and match.end() == len(normalized_input)))
    return matches


def _drop_shadowed_matches(matches: list[_AliasMatch]) -> list[_AliasMatch]:
    visible: list[_AliasMatch] = []
    for match in matches:
        shadowed = False
        for other in matches:
            if other is match:
                continue
            if other.start <= match.start and other.end >= match.end and other.span_length > match.span_length:
                shadowed = True
                break
        if not shadowed:
            visible.append(match)
    return visible


def _pick_representative(matches: list[_AliasMatch]) -> _AliasMatch:
    return max(matches, key=lambda item: (1 if item.exact else 0, item.span_length, item.alias_token_count, len(item.alias)))


def _is_compatible(chosen: AreaEntry, other: AreaEntry) -> bool:
    if other.kind == "macro":
        return other.macro_area == chosen.macro_area
    if other.kind == "group":
        return other.macro_area == chosen.macro_area and other.group_area == chosen.group_area
    return other.macro_area == chosen.macro_area and other.group_area == chosen.group_area and other.micro_area == chosen.micro_area


def _resolve_matches(matches: list[_AliasMatch]) -> _AliasMatch | None:
    if not matches:
        return None
    visible = _drop_shadowed_matches(matches)
    grouped: dict[str, list[_AliasMatch]] = {}
    for match in visible:
        grouped.setdefault(match.entry.canonical_key, []).append(match)
    canonical_matches = [_pick_representative(group) for group in grouped.values()]
    top_specificity = max(match.entry.specificity for match in canonical_matches)
    contenders = [match for match in canonical_matches if match.entry.specificity == top_specificity]
    if len(contenders) != 1:
        return None
    chosen = contenders[0]
    for other in canonical_matches:
        if other.entry.canonical_key == chosen.entry.canonical_key:
            continue
        if not _is_compatible(chosen.entry, other.entry):
            return None
    return chosen


def normalize_area(raw: object, aliases: dict[str, str] | None = None) -> AreaNormalizationResult:
    text = str(raw or "").strip()
    if not text:
        return AreaNormalizationResult("", None, "low", ["empty_area"])
    cleaned = _clean(text)
    if aliases is not None and cleaned in aliases:
        entry = _entry_for_canonical(aliases[cleaned])
        if entry:
            return _result_from_match(text, _AliasMatch(entry, cleaned, 0, len(cleaned), True))

    exact = _resolve_matches(_find_matches(cleaned, exact_only=True))
    if exact is not None:
        return _result_from_match(text, exact)
    resolved = _resolve_matches(_find_matches(cleaned, exact_only=False))
    if resolved is None:
        warning = "ambiguous_area" if _find_matches(cleaned, exact_only=False) else "unknown_area"
        return AreaNormalizationResult(text, None, "low", [warning])
    return _result_from_match(text, resolved)


def macro_area(canonical_area: str | None) -> str | None:
    if canonical_area is None:
        return None
    entry = _entry_for_canonical(canonical_area)
    if entry:
        return entry.macro_area
    return canonical_area if canonical_area.startswith("Surabaya ") else None


def area_aliases_for_text(text: str) -> tuple[str, ...]:
    normalized = normalize_area(text)
    entry = _entry_for_canonical(normalized.canonical_area)
    return entry.aliases if entry else ()


def area_family_labels(canonical_area: str | None) -> tuple[str, ...]:
    entry = _entry_for_canonical(canonical_area)
    if entry is None:
        return ()
    return tuple(
        other.canonical_area
        for other in AREA_ENTRIES
        if other.macro_area == entry.macro_area
        and (
            other.canonical_area == entry.macro_area
            or (entry.group_area and other.group_area == entry.group_area)
            or (entry.kind == "macro")
        )
    )
