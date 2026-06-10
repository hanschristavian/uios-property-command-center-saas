from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .area_normalizer import macro_area, normalize_area


PROPERTY_TYPE_ALIASES = {
    "rumah": "house",
    "house": "house",
    "ruko": "ruko",
    "apartment": "apartment",
    "apartemen": "apartment",
    "apart": "apartment",
    "tanah": "land",
    "kavling": "land",
    "land": "land",
}


@dataclass(frozen=True)
class MatchResult:
    buyer_request_id: str | None
    listing_id: str | None
    score: int
    confidence: str = "medium"
    explanations: list[str] = field(default_factory=list)
    blocked_reasons: list[str] = field(default_factory=list)
    score_breakdown: dict[str, int] = field(default_factory=dict)

    def as_dict(self) -> dict[str, object]:
        return {
            "buyer_request_id": self.buyer_request_id,
            "listing_id": self.listing_id,
            "score": self.score,
            "confidence": self.confidence,
            "explanations": list(self.explanations),
            "blocked_reasons": list(self.blocked_reasons),
            "score_breakdown": dict(self.score_breakdown),
        }


def _value(row: dict[str, Any], *names: str) -> Any:
    for name in names:
        if row.get(name) is not None:
            return row[name]
    return None


def _budget_overlap(request: dict[str, Any], listing: dict[str, Any]) -> bool:
    req_min = _value(request, "budget_min", "min_value") or 0
    req_max = _value(request, "budget_max", "max_value") or 0
    price = _value(listing, "price", "asking_price")
    if not price or not req_max:
        return False
    return req_min <= price <= req_max


def _canonical(value: Any) -> str | None:
    if not value:
        return None
    normalized = normalize_area(value)
    return normalized.canonical_area or str(value)


def _property_type(value: Any) -> str | None:
    text = str(value or "").strip().casefold()
    return PROPERTY_TYPE_ALIASES.get(text, text or None)


def _request_type(value: Any) -> str:
    text = str(value or "").strip().upper()
    if text in {"BUYER", "BUY", "SALE"}:
        return "BUYER"
    if text in {"RENTER", "RENT", "SEWA"}:
        return "RENTER"
    return "UNKNOWN"


def score_listing(request: dict[str, Any], listing: dict[str, Any]) -> MatchResult:
    score = 0
    explanations: list[str] = []
    blocked: list[str] = []
    breakdown: dict[str, int] = {}

    req_kind = _request_type(_value(request, "request_type", "type"))
    listing_deal_type = str(_value(listing, "deal_type") or "").strip().upper()
    if req_kind == "RENTER" and listing_deal_type not in {"RENT", "BOTH"}:
        blocked.append("renter_request_not_matched_to_sale_listing")
        return MatchResult(
            buyer_request_id=_value(request, "id", "buyer_request_id", "request_id"),
            listing_id=_value(listing, "id", "listing_id"),
            score=0,
            confidence="low",
            explanations=["request_type_renter"],
            blocked_reasons=blocked,
            score_breakdown={},
        )
    if req_kind == "UNKNOWN":
        explanations.append("request_type_unknown")

    if _budget_overlap(request, listing):
        breakdown["budget"] = 35
        score += breakdown["budget"]
        explanations.append("budget_overlap")
    else:
        blocked.append("budget_mismatch")

    request_area = _canonical(_value(request, "preferred_area", "area"))
    listing_area = _canonical(_value(listing, "area", "canonical_area"))
    if request_area and listing_area and request_area.casefold() == listing_area.casefold():
        breakdown["area"] = 30
        score += breakdown["area"]
        explanations.append("area_match")
    elif request_area and listing_area and macro_area(request_area) and macro_area(request_area) == macro_area(listing_area):
        breakdown["area"] = 18
        score += breakdown["area"]
        explanations.append("macro_area_match")
    elif request_area and listing_area:
        explanations.append("different_area")
    else:
        blocked.append("missing_area_evidence")

    request_type = _property_type(_value(request, "property_type"))
    listing_type = _property_type(_value(listing, "property_type"))
    if request_type and listing_type and request_type == listing_type:
        breakdown["property_type"] = 20
        score += breakdown["property_type"]
        explanations.append("property_type_match")
    elif request_type and listing_type:
        blocked.append("property_type_mismatch")

    min_bedrooms = _value(request, "min_bedrooms", "bedrooms_min")
    bedrooms = _value(listing, "bedrooms")
    if min_bedrooms and bedrooms:
        if int(bedrooms) >= int(min_bedrooms):
            breakdown["bedrooms"] = 7
            score += breakdown["bedrooms"]
            explanations.append("bedroom_fit")
        else:
            blocked.append("bedroom_shortfall")

    min_bathrooms = _value(request, "min_bathrooms", "bathrooms_min")
    bathrooms = _value(listing, "bathrooms")
    if min_bathrooms and bathrooms:
        if int(bathrooms) >= int(min_bathrooms):
            breakdown["bathrooms"] = 3
            score += breakdown["bathrooms"]
            explanations.append("bathroom_fit")
        else:
            blocked.append("bathroom_shortfall")

    if str(_value(listing, "freshness_status") or "").casefold() in {"fresh", "new"}:
        breakdown["freshness"] = 3
        score += breakdown["freshness"]
        explanations.append("listing_fresh")

    status = str(_value(listing, "status", "listing_status") or "ACTIVE").casefold()
    if status not in {"active", "hot"}:
        blocked.append("listing_not_active")
        score -= 25

    confidence = "high" if score >= 80 and not blocked else "medium" if score >= 55 else "low"

    return MatchResult(
        buyer_request_id=_value(request, "id", "buyer_request_id", "request_id"),
        listing_id=_value(listing, "id", "listing_id"),
        score=max(0, min(score, 100)),
        confidence=confidence,
        explanations=explanations,
        blocked_reasons=blocked,
        score_breakdown=breakdown,
    )


def match_buyer_request_to_listings(request: dict[str, Any], listings: list[dict[str, Any]], *, min_score: int = 50) -> list[MatchResult]:
    results = [score_listing(request, listing) for listing in listings]
    return sorted((item for item in results if item.score >= min_score), key=lambda item: item.score, reverse=True)
