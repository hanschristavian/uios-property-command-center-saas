from __future__ import annotations

import re
from dataclasses import dataclass, field

from .area_normalizer import AREA_ALIASES, normalize_area
from .budget_parser import parse_budget


PRICE_PER_M2_PATTERN = re.compile(
    r"(?P<amount>\d+(?:[.,]\d+)?)\s*(?P<unit>jt|juta|m|b|miliar)\s*(?:(?:/|per)\s*m\s*(?:2|²))\b",
    re.IGNORECASE,
)
EXPLICIT_TOTAL_PRICE_PATTERN = re.compile(
    r"\b(?:harga(?:\s+jual)?|price|rp|idr)\b\s*[:\-]?\s*(?P<amount>\d+(?:[.,]\d+)?)\s*(?P<unit>jt|juta|m|b|miliar)\b(?!\s*(?:/|per)\s*m\s*(?:2|²))",
    re.IGNORECASE,
)
FINAL_PRICE_UPDATE_PATTERN = re.compile(
    r"\b(?:jadi\s+(?:harga\s+)?|harga\s+jadi\s*|harga\s+sekarang\s*|harga\s+terbaru\s*|turun\s+jadi\s*|turun\s+ke\s*|sekarang\s*|now\s*|final\s*|last\s+price\s*)"
    r"(?P<amount>\d+(?:[.,]\d+)?)\s*(?P<unit>jt|juta|m|b|miliar)\b",
    re.IGNORECASE,
)
FINAL_PRICE_UPDATE_TRAILING_CONTEXT_PATTERN = re.compile(r"(?P<amount>\d+(?:[.,]\d+)?)\s*(?P<unit>jt|juta|m|b|miliar)\s*nett\b", re.IGNORECASE)
STALE_PRICE_CONTEXT_PATTERN = re.compile(r"\b(?:harga\s+awal|harga\s+terdahulu|harga\s+sebelumnya|dari\s+harga|turun\s+dari)\b", re.IGNORECASE)
STRIKETHROUGH_PATTERN = re.compile(r"~[^~]*~")
LAND_ONLY_PATTERN = re.compile(r"\b(?:kavling|tanah|hitung tanah)\b", re.IGNORECASE)


@dataclass(frozen=True)
class ListingParseResult:
    title: str | None
    area: str | None
    price: int | None
    property_type: str | None
    land_size: int | None
    building_size: int | None
    bedrooms: int | None
    bathrooms: int | None
    agent_name: str | None
    agent_phone: str | None
    raw_text: str
    confidence: str
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return self.__dict__ | {"warnings": list(self.warnings)}


def _int_match(pattern: str, text: str) -> int | None:
    match = re.search(pattern, text, re.IGNORECASE)
    return int(match.group(1)) if match else None


def _amount(number_text: str, unit_text: str) -> int | None:
    try:
        number = float((number_text or "").replace(",", "."))
    except ValueError:
        return None
    unit = (unit_text or "").casefold()
    if unit in {"jt", "juta"}:
        return int(round(number * 1_000_000))
    if unit in {"m", "b", "miliar"}:
        return int(round(number * 1_000_000_000))
    return None


def _without_strikethrough(raw_text: str) -> str:
    return STRIKETHROUGH_PATTERN.sub(" ", raw_text or "")


def _final_price_match(raw_text: str) -> int | None:
    latest_price: int | None = None
    for pattern in (FINAL_PRICE_UPDATE_PATTERN, FINAL_PRICE_UPDATE_TRAILING_CONTEXT_PATTERN):
        for match in pattern.finditer(raw_text):
            amount = _amount(match.group("amount"), match.group("unit"))
            if amount is not None:
                latest_price = amount
    return latest_price


def _stale_context(cleaned_text: str, match_start: int) -> bool:
    context = cleaned_text[max(0, match_start - 48) : match_start]
    return bool(STALE_PRICE_CONTEXT_PATTERN.search(context))


def parse_explicit_total_price(raw_text: str) -> int | None:
    # Ported from local UIOS behavior; old repo remains reference-only.
    cleaned = _without_strikethrough(raw_text or "")
    final_price = _final_price_match(cleaned)
    if final_price is not None:
        return final_price
    latest_price: int | None = None
    for match in EXPLICIT_TOTAL_PRICE_PATTERN.finditer(cleaned):
        if _stale_context(cleaned, match.start()):
            continue
        amount = _amount(match.group("amount"), match.group("unit"))
        if amount is not None:
            latest_price = amount
    return latest_price


def parse_price_per_m2(raw_text: str) -> int | None:
    match = PRICE_PER_M2_PATTERN.search(raw_text or "")
    if not match:
        return None
    return _amount(match.group("amount"), match.group("unit"))


def effective_listing_price(raw_text: str, *, property_type: str | None = None, land_size: int | None = None) -> int | None:
    explicit = parse_explicit_total_price(raw_text)
    if explicit is not None:
        return explicit
    ppm = parse_price_per_m2(raw_text)
    if ppm is not None and land_size and (property_type == "land" or LAND_ONLY_PATTERN.search(raw_text)):
        return ppm * land_size
    return parse_budget(raw_text).max_value


def _property_type(text: str) -> str | None:
    lowered = text.casefold()
    if "ruko" in lowered:
        return "ruko"
    if "apart" in lowered:
        return "apartment"
    if "tanah" in lowered or "kavling" in lowered:
        return "land"
    if "rumah" in lowered or "house" in lowered:
        return "house"
    return None


def parse_listing_text(raw: object) -> ListingParseResult:
    text = str(raw or "").strip()
    if not text:
        return ListingParseResult(
            title=None,
            area=None,
            price=None,
            property_type=None,
            land_size=None,
            building_size=None,
            bedrooms=None,
            bathrooms=None,
            agent_name=None,
            agent_phone=None,
            raw_text="",
            confidence="low",
            warnings=["empty_listing"],
        )
    price_mentions = re.findall(r"\d+(?:[.,]\d+)?\s*(?:jt|juta|miliar|milyar|m|b)\b", text, flags=re.IGNORECASE)
    warnings: list[str] = []
    numbered_lines = re.findall(r"(?m)^\s*(?:\d+[\.)]|[-*])\s+\S+", text)
    area_hits = [alias for alias in AREA_ALIASES if re.search(rf"\b{re.escape(alias)}\b", text.casefold())]
    if (len(price_mentions) > 1 and len(numbered_lines) > 1) or (len(numbered_lines) > 1 and len(set(area_hits)) > 1):
        warnings.append("ambiguous_multi_listing_blob")
        return ListingParseResult(
            title=None,
            area=None,
            price=None,
            property_type=None,
            land_size=None,
            building_size=None,
            bedrooms=None,
            bathrooms=None,
            agent_name=None,
            agent_phone=None,
            raw_text=text,
            confidence="low",
            warnings=warnings,
        )

    area = None
    for alias in sorted(AREA_ALIASES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", text.casefold()):
            area = normalize_area(alias).canonical_area
            break

    budget = parse_budget(text)
    land_size = _int_match(r"\b(?:LT|luas\s+tanah)\s*[:=]?\s*(\d+)", text)
    building_size = _int_match(r"\b(?:LB|luas\s+bangunan)\s*[:=]?\s*(\d+)", text)
    bedrooms = _int_match(r"\b(?:KT|bed(?:room)?s?)\s*[:=]?\s*(\d+)", text) or _int_match(r"\b(\d+)(?:\s*\+\s*\d+)?\s*KT\b", text)
    bathrooms = _int_match(r"\b(?:KM|bath(?:room)?s?)\s*[:=]?\s*(\d+)", text) or _int_match(r"\b(\d+)(?:\s*\+\s*\d+)?\s*KM\b", text)
    phone_match = re.search(r"(\+?62|0)8[\d\s-]{7,15}", text)
    agent_match = re.search(r"(?:agent|agen|cp|contact|kontak|wa)\s*[:=-]?\s*([A-Za-z][A-Za-z\s]{1,40})", text, re.IGNORECASE)
    title = next((line.strip(" -") for line in text.splitlines() if line.strip()), text[:80])
    property_type = _property_type(text)
    price = effective_listing_price(text, property_type=property_type, land_size=land_size)
    if area is None:
        warnings.append("area_not_identified")
    if price is None:
        warnings.append("price_not_identified")
    if budget.warnings:
        warnings.extend(budget.warnings)
    confidence = "high" if area and price else "medium" if area or price else "low"
    return ListingParseResult(
        title=title,
        area=area,
        price=price,
        property_type=property_type,
        land_size=land_size,
        building_size=building_size,
        bedrooms=bedrooms,
        bathrooms=bathrooms,
        agent_name=agent_match.group(1).strip() if agent_match else None,
        agent_phone=re.sub(r"\D", "", phone_match.group(0)) if phone_match else None,
        raw_text=text,
        confidence=confidence,
        warnings=warnings,
    )
