from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median
from typing import Any

from .area_normalizer import normalize_area
from .listing_parser import effective_listing_price


@dataclass(frozen=True)
class ValueCheckResult:
    verdict: str
    confidence: str
    median_sold_price: int | None
    asking_price: int | None
    discount_to_median_pct: float | None
    price_delta: int | None = None
    comps_used: int = 0
    excluded_reasons: list[str] = field(default_factory=list)
    disclaimer: str = "Decision support only; not a guaranteed valuation or legal appraisal."
    warnings: list[str] = field(default_factory=list)
    included_comp_ids: list[str] = field(default_factory=list)
    included_comp_evidence: list[dict[str, Any]] = field(default_factory=list)
    included_reasons: list[list[str]] = field(default_factory=list)
    excluded_comp_rows: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return self.__dict__ | {
            "warnings": list(self.warnings),
            "included_comp_ids": list(self.included_comp_ids),
            "included_comp_evidence": list(self.included_comp_evidence),
            "included_reasons": list(self.included_reasons),
            "excluded_comp_rows": list(self.excluded_comp_rows),
        }


def _safe_int(value: Any) -> int | None:
    if value in {None, ""}:
        return None
    try:
        return int(float(str(value).replace(",", ".")))
    except (TypeError, ValueError):
        return None


def _canonical_area(value: Any) -> str:
    normalized = normalize_area(value)
    return (normalized.canonical_area or str(value or "")).casefold()


def _property_type(row: dict[str, Any]) -> str:
    return str(row.get("property_type") or "").strip().casefold()


def _within_tolerance(left: int | None, right: int | None, tolerance: float) -> bool | None:
    if left is None or right is None or left <= 0 or right <= 0:
        return None
    return abs(left - right) / max(left, right) <= tolerance


def _listing_price(listing: dict[str, Any]) -> int | None:
    raw_text = str(listing.get("raw_post_text") or listing.get("notes") or listing.get("title") or "")
    parsed = effective_listing_price(raw_text, property_type=str(listing.get("property_type") or ""), land_size=_safe_int(listing.get("land_size")))
    return parsed or _safe_int(listing.get("price") or listing.get("asking_price"))


def _comp_matches_listing(comp: dict[str, Any], listing: dict[str, Any]) -> tuple[bool, list[str], list[str]]:
    reasons: list[str] = []
    warnings: list[str] = []
    listing_area = _canonical_area(listing.get("area") or listing.get("canonical_area"))
    comp_area = _canonical_area(comp.get("canonical_area") or comp.get("area") or comp.get("cluster_or_title"))
    if not listing_area or not comp_area or listing_area != comp_area:
        return False, reasons, ["area_mismatch"]
    reasons.append("same_area")

    listing_type = _property_type(listing)
    comp_type = _property_type(comp)
    if listing_type and comp_type and listing_type != comp_type:
        return False, reasons, ["property_type_mismatch"]
    if listing_type and comp_type:
        reasons.append("same_property_type")

    land_match = _within_tolerance(_safe_int(listing.get("land_size")), _safe_int(comp.get("land_size")), 0.30)
    if land_match is False:
        return False, reasons, ["land_size_outside_tolerance"]
    if land_match is True:
        reasons.append("land_size_comparable")
    else:
        warnings.append("missing_land_size_similarity")

    building_match = _within_tolerance(_safe_int(listing.get("building_size")), _safe_int(comp.get("building_size")), 0.40)
    if building_match is False:
        return False, reasons, ["building_size_outside_tolerance"]
    if building_match is True:
        reasons.append("building_size_comparable")
    else:
        warnings.append("missing_building_size_similarity")
    return True, reasons, warnings


def _confidence(count: int, reasons_by_comp: list[list[str]]) -> str:
    spec_comparable = sum(1 for reasons in reasons_by_comp if "land_size_comparable" in reasons and "building_size_comparable" in reasons)
    if count >= 5 and spec_comparable >= 3:
        return "high"
    if count >= 3 and spec_comparable >= 1:
        return "medium"
    if count >= 2:
        return "low"
    return "insufficient"


def _verdict(count: int, confidence: str, gap_pct: float | None, warnings: list[str]) -> str:
    if count < 2:
        return "INSUFFICIENT_SOLD_COMPS"
    if confidence == "low" and ("missing_land_size_similarity" in warnings or "missing_building_size_similarity" in warnings):
        return "REVIEW_MANUALLY"
    if gap_pct is None:
        return "REVIEW_MANUALLY"
    if gap_pct <= -10:
        return "UNDER_MARKET_STRONG"
    if -10 < gap_pct <= -5:
        return "UNDER_MARKET_WEAK"
    if abs(gap_pct) <= 5:
        return "FAIR"
    if gap_pct > 10:
        return "OVERPRICED"
    return "REVIEW_MANUALLY"


def value_check(listing: dict[str, Any], sold_comps: list[dict[str, Any]]) -> ValueCheckResult:
    # Ported from local UIOS behavior; old repo remains reference-only.
    area = _canonical_area(listing.get("area") or listing.get("canonical_area"))
    asking = _listing_price(listing)
    if not area or not asking:
        return ValueCheckResult("REVIEW_MANUALLY", "low", None, asking, None, None, 0, ["missing_listing_area_or_price"], warnings=["missing_listing_area_or_price"])

    matching_prices: list[int] = []
    excluded: list[dict[str, Any]] = []
    included_ids: list[str] = []
    included_evidence: list[dict[str, Any]] = []
    reasons_by_comp: list[list[str]] = []
    warnings: list[str] = []
    for index, comp in enumerate(sold_comps):
        sold_price = _safe_int(comp.get("sold_price"))
        if sold_price is None or sold_price <= 0:
            excluded.append({"sold_id": comp.get("id") or comp.get("sold_id") or str(index), "reason": "missing_sold_price"})
            continue
        status_text = " ".join(str(comp.get(key) or "").casefold() for key in ("status", "review_status", "confidence", "notes"))
        if any(token in status_text for token in ("rejected", "duplicate", "do_not_use")):
            excluded.append({"sold_id": comp.get("id") or comp.get("sold_id") or str(index), "reason": "rejected_or_duplicate"})
            continue
        matched, reasons, comp_warnings = _comp_matches_listing(comp, listing)
        if not matched:
            excluded.append({"sold_id": comp.get("id") or comp.get("sold_id") or str(index), "reason": comp_warnings[0] if comp_warnings else "not_comparable"})
            continue
        matching_prices.append(sold_price)
        included_ids.append(str(comp.get("id") or comp.get("sold_id") or index))
        included_evidence.append(
            {
                "id": str(comp.get("id") or comp.get("sold_id") or index),
                "source_message_key": comp.get("source_message_key"),
                "source_listing_message_key": comp.get("source_listing_message_key"),
                "sold_comp_fingerprint": comp.get("sold_comp_fingerprint"),
                "source_confidence": comp.get("source_confidence") or comp.get("confidence"),
                "evidence_type": comp.get("evidence_type"),
            }
        )
        reasons_by_comp.append(reasons)
        warnings.extend(comp_warnings)

    if len(matching_prices) < 2:
        result_warnings = sorted(set(warnings + ["decision_support_not_valuation", "fewer_than_two_comparable_sold_comps"]))
        return ValueCheckResult(
            "INSUFFICIENT_SOLD_COMPS",
            "insufficient",
            None,
            int(asking),
            None,
            None,
            len(matching_prices),
            ["different_area_or_missing_price"],
            warnings=result_warnings,
            included_comp_ids=included_ids,
            included_comp_evidence=included_evidence,
            included_reasons=reasons_by_comp,
            excluded_comp_rows=excluded,
        )

    med = int(median(matching_prices))
    gap = int(asking) - med
    gap_pct = round((gap / med) * 100, 2)
    discount_pct = round(((med - int(asking)) / med) * 100, 2)
    confidence = _confidence(len(matching_prices), reasons_by_comp)
    verdict = _verdict(len(matching_prices), confidence, gap_pct, warnings)
    result_warnings = sorted(set(warnings + ["decision_support_not_valuation"]))
    return ValueCheckResult(
        verdict,
        confidence,
        med,
        int(asking),
        discount_pct,
        med - int(asking),
        len(matching_prices),
        [],
        warnings=result_warnings,
        included_comp_ids=included_ids,
        included_comp_evidence=included_evidence,
        included_reasons=reasons_by_comp,
        excluded_comp_rows=excluded,
    )
