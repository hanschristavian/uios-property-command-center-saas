from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .area_normalizer import AREA_ALIASES, normalize_area
from .budget_parser import parse_budget, parse_property_budget_amount, parse_property_budget_range


REQUEST_BUDGET_CUE_PATTERN = re.compile(
    r"\b(?:budget|bujet|budgetnya|harga|range|kisaran|maksimum|maksimal|maks|max|minimum|min|under|dibawah|di bawah)\b",
    flags=re.IGNORECASE,
)
REQUEST_BUDGET_UNKNOWN_PATTERN = re.compile(r"\b(?:mengikuti|menyesuaikan|nego|flexible|fleksibel)\b", flags=re.IGNORECASE)
REQUEST_BUDGET_MAX_PATTERN = re.compile(r"\b(?:under|dibawah|di bawah|maksimum|maksimal|maks|max)\b", flags=re.IGNORECASE)
REQUEST_BUDGET_MIN_PATTERN = re.compile(r"\b(?:minimum|min)\b", flags=re.IGNORECASE)
REQUEST_BUDGET_AMOUNT_PATTERN = re.compile(r"(\d+(?:[.,]\d+)?\s*(?:jt|juta|m(?!\d)|b|miliar))", flags=re.IGNORECASE)
REQUEST_BUDGET_RANGE_PATTERN = re.compile(
    r"(\d+(?:[.,]\d+)?\s*(?:jt|juta|m(?!\d)|b|miliar)?)\s*"
    r"(?:-|sampai|sd|s/d|to)\s*"
    r"(\d+(?:[.,]\d+)?\s*(?:jt|juta|m(?!\d)|b|miliar))",
    flags=re.IGNORECASE,
)
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?62|0)[\d\s\-()]{7,20}\d(?!\w)")
URL_PATTERN = re.compile(r"(?:https?://|wa\.me/)\S+", re.IGNORECASE)
SPEC_NOISE_PATTERN = re.compile(
    r"\b(?:kt|km|lt|lb|luas(?:\s+tanah|\s+bangunan)?|parkir|carport)\b"
    r"[^,\n;]{0,60}?"
    r"\d+(?:[.,]\d+)?(?:\s*(?:-|sampai|sd|s/d|to)\s*\d+(?:[.,]\d+)?)?"
    r"\s*(?:m2|m²|meter)?",
    flags=re.IGNORECASE,
)
ROOM_COMPACT_NOISE_PATTERN = re.compile(r"\b\d+(?:\s*\+\s*\d+)?\s*(?:kt|km)\b", flags=re.IGNORECASE)
SIZE_UNIT_NOISE_PATTERN = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:-|sampai|sd|s/d|to)\s*\d+(?:[.,]\d+)?\s*(?:m2|m²|meter)\b", flags=re.IGNORECASE)


@dataclass(frozen=True)
class BuyerRequestParseResult:
    budget_min: int | None
    budget_max: int | None
    preferred_area: str | None
    property_type: str | None
    timeline: str | None
    financing: str | None
    request_type: str | None
    intent_hint: str | None
    raw_text: str
    confidence: str
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return self.__dict__ | {"warnings": list(self.warnings)}


def _type(text: str) -> str | None:
    lowered = text.casefold()
    if "ruko" in lowered:
        return "ruko"
    if "apart" in lowered:
        return "apartment"
    if "tanah" in lowered:
        return "land"
    if "rumah" in lowered or "house" in lowered:
        return "house"
    return None


def _timeline(text: str) -> str | None:
    lowered = text.casefold()
    if "urgent" in lowered or "cepat" in lowered or "minggu ini" in lowered:
        return "urgent"
    if "bulan" in lowered:
        return "this_quarter"
    if "tahun" in lowered:
        return "this_year"
    return None


def _financing(text: str) -> str | None:
    lowered = text.casefold()
    if "kpr" in lowered:
        return "kpr"
    if "cash" in lowered or "tunai" in lowered:
        return "cash"
    return None


def _strip_non_budget_numbers(fragment: str) -> str:
    text = URL_PATTERN.sub(" ", fragment or "")
    text = PHONE_PATTERN.sub(" ", text)
    text = SPEC_NOISE_PATTERN.sub(" ", text)
    text = ROOM_COMPACT_NOISE_PATTERN.sub(" ", text)
    text = SIZE_UNIT_NOISE_PATTERN.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def request_budget_fragments(body: str) -> list[str]:
    fragments: list[str] = []
    for raw_line in re.split(r"[\r\n;]+", body or ""):
        line = raw_line.strip()
        if not line:
            continue
        if not REQUEST_BUDGET_CUE_PATTERN.search(line):
            continue
        cleaned = _strip_non_budget_numbers(line)
        if cleaned:
            fragments.append(cleaned)
    return fragments


def request_budget_range_from_fragment(fragment: str) -> dict[str, Any] | None:
    if REQUEST_BUDGET_UNKNOWN_PATTERN.search(fragment) and not REQUEST_BUDGET_AMOUNT_PATTERN.search(fragment):
        return None
    range_match = REQUEST_BUDGET_RANGE_PATTERN.search(fragment)
    if range_match:
        parsed_range = parse_property_budget_range(range_match.group(0), require_unit=True)
        if parsed_range is not None and (parsed_range.budget_min is not None or parsed_range.budget_max is not None):
            return {
                "budget_min": parsed_range.budget_min,
                "budget_max": parsed_range.budget_max,
                "budget_approximate": False,
                "matched_texts": [range_match.group(0)],
            }

    amount_match = REQUEST_BUDGET_AMOUNT_PATTERN.search(fragment)
    if not amount_match:
        return None
    amount = parse_property_budget_amount(amount_match.group(1), require_unit=True)
    if amount is None:
        return None
    if REQUEST_BUDGET_MAX_PATTERN.search(fragment):
        return {"budget_min": None, "budget_max": amount, "budget_approximate": False, "matched_texts": [amount_match.group(1)]}
    if REQUEST_BUDGET_MIN_PATTERN.search(fragment):
        return {"budget_min": amount, "budget_max": None, "budget_approximate": False, "matched_texts": [amount_match.group(1)]}
    return {"budget_min": amount, "budget_max": amount, "budget_approximate": False, "matched_texts": [amount_match.group(1)]}


def parse_request_budget_range(body: str) -> dict[str, Any]:
    # Ported from local UIOS behavior; old repo remains reference-only.
    for fragment in request_budget_fragments(body):
        parsed = request_budget_range_from_fragment(fragment)
        if parsed:
            return parsed
    return {"budget_min": None, "budget_max": None, "budget_approximate": False, "matched_texts": []}


def parse_buyer_request_text(raw: object) -> BuyerRequestParseResult:
    text = str(raw or "").strip()
    if not text:
        return BuyerRequestParseResult(None, None, None, None, None, None, None, None, "", "low", ["empty_request"])
    area = None
    for alias in sorted(AREA_ALIASES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", text.casefold()):
            area = normalize_area(alias).canonical_area
            break
    budget_fields = parse_request_budget_range(text)
    fallback_budget = parse_budget(text, rent_context=bool(re.search(r"\b(sewa|rent|kontrak|tahunan|tahun)\b", text, re.IGNORECASE)))
    if budget_fields.get("matched_texts"):
        budget_min = budget_fields.get("budget_min")
        budget_max = budget_fields.get("budget_max")
    else:
        budget_min = fallback_budget.min_value
        budget_max = fallback_budget.max_value
    warnings: list[str] = []
    if area is None:
        warnings.append("preferred_area_not_identified")
    if budget_min is None and budget_max is None:
        warnings.append("budget_not_identified")
    if budget_fields.get("matched_texts"):
        warnings.extend(fallback_budget.warnings)
    confidence = "high" if area and budget_max else "medium" if area or budget_max else "low"
    return BuyerRequestParseResult(
        budget_min=budget_min,
        budget_max=budget_max,
        preferred_area=area,
        property_type=_type(text),
        timeline=_timeline(text),
        financing=_financing(text),
        request_type="renter" if re.search(r"\b(sewa|rent|kontrak)\b", text, re.IGNORECASE) else "buyer",
        intent_hint="investment" if re.search(r"\b(invest|investasi)\b", text, re.IGNORECASE) else "own_use" if re.search(r"\b(own use|pakai sendiri|tinggal)\b", text, re.IGNORECASE) else None,
        raw_text=text,
        confidence=confidence,
        warnings=warnings,
    )
