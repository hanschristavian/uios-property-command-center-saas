from __future__ import annotations

import re
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import lru_cache
from importlib import resources
from typing import Any

from .area_normalizer import macro_area, normalize_area
from .budget_parser import PropertyBudgetRange, extract_budget_range_from_command
from .listing_parser import effective_listing_price


SEARCH_RESULT_LIMIT = 20


@lru_cache(maxsize=1)
def _fallback_rules() -> dict[str, tuple[int, tuple[tuple[str, str], ...]]]:
    # Ported from local UIOS config/area_search_fallbacks.json; the SaaS keeps a
    # package copy and never reads the old repo at runtime.
    raw = resources.files(__package__).joinpath("data", "area_search_fallbacks.json").read_text(encoding="utf-8")
    payload = json.loads(raw)
    rules: dict[str, tuple[int, tuple[tuple[str, str], ...]]] = {}
    if not isinstance(payload, dict):
        return rules
    for label, rule in payload.items():
        if not isinstance(rule, dict):
            continue
        steps = []
        for item in rule.get("fallbacks") or []:
            if isinstance(item, dict) and item.get("label"):
                steps.append((str(item.get("label")), str(item.get("reason") or "")))
        rules[str(label)] = (int(rule.get("min_results") or 5), tuple(steps))
    return rules


@dataclass(frozen=True)
class SearchQuery:
    raw_query: str
    keyword: str
    budget_min: int | None = None
    budget_max: int | None = None
    budget_label: str = ""
    full_context: bool = False
    include_sold: bool = False
    rent_intent: bool = False
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "raw_query": self.raw_query,
            "keyword": self.keyword,
            "budget_min": self.budget_min,
            "budget_max": self.budget_max,
            "budget_label": self.budget_label,
            "full_context": self.full_context,
            "include_sold": self.include_sold,
            "rent_intent": self.rent_intent,
            "warnings": list(self.warnings),
        }


def _clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value if value is not None else "").strip())


def _fold(value: Any) -> str:
    return re.sub(r"[^0-9a-z]+", " ", _clean(value).casefold()).strip()


def _strip_flags(raw_query: str) -> tuple[str, bool, bool]:
    text, sold_count = re.subn(r"(?i)(^|\s)--include-sold(?=\s|$)", " ", raw_query or "")
    text, full_count = re.subn(r"(?i)(^|\s)(?:--full|full)(?=\s|$)", " ", text)
    return re.sub(r"\s+", " ", text).strip(), sold_count > 0, full_count > 0


def parse_search_query(raw_query: str, *, full_context: bool = False, include_sold: bool = False) -> SearchQuery:
    text, flag_include_sold, flag_full = _strip_flags(raw_query or "")
    budget: PropertyBudgetRange | None = extract_budget_range_from_command(text)
    keyword = budget.remaining_query_text if budget else text
    rent_intent = bool(re.search(r"\b(sewa|rent|kontrak|tahunan|tahun)\b", keyword, re.IGNORECASE))
    keyword = re.sub(r"\b(?:sewa|rent|kontrak|tahunan|tahun)\b", " ", keyword, flags=re.IGNORECASE)
    keyword = re.sub(r"\s+", " ", keyword).strip()
    return SearchQuery(
        raw_query=raw_query,
        keyword=keyword,
        budget_min=budget.budget_min if budget else None,
        budget_max=budget.budget_max if budget else None,
        budget_label=budget.normalized_label if budget else "",
        full_context=full_context or flag_full,
        include_sold=include_sold or flag_include_sold,
        rent_intent=rent_intent,
    )


def _row_id(row: dict[str, Any]) -> str:
    return _clean(row.get("id") or row.get("listing_id") or row.get("request_id") or row.get("sold_id"))


def _row_text(row: dict[str, Any]) -> str:
    return " ".join(
        _clean(row.get(key))
        for key in (
            "area",
            "preferred_area",
            "canonical_area",
            "title",
            "property_type",
            "micro_area",
            "group_area",
            "raw_post_text",
            "notes",
        )
        if _clean(row.get(key))
    )


def _listing_price(row: dict[str, Any]) -> int | None:
    raw_text = _row_text(row)
    parsed = effective_listing_price(raw_text, property_type=_clean(row.get("property_type")), land_size=_safe_int(row.get("land_size")))
    return parsed or _safe_int(row.get("price") or row.get("asking_price"))


def _safe_int(value: Any) -> int | None:
    if value in {None, ""}:
        return None
    try:
        return int(float(str(value).replace(",", ".")))
    except (TypeError, ValueError):
        return None


def _canonical(value: Any) -> str | None:
    result = normalize_area(value)
    return result.canonical_area or (_clean(value) or None)


def _row_area(row: dict[str, Any], *fields: str) -> str | None:
    for field in fields or ("area", "preferred_area", "canonical_area", "micro_area", "group_area", "title", "raw_post_text"):
        value = row.get(field)
        if value:
            canonical = _canonical(value)
            if canonical:
                return canonical
    return None


def _matches_area(row: dict[str, Any], query: SearchQuery, *, keyword_override: str | None = None, area_fields: tuple[str, ...] = ("area", "canonical_area", "micro_area", "group_area", "title", "raw_post_text")) -> tuple[bool, str]:
    keyword = keyword_override if keyword_override is not None else query.keyword
    if not keyword:
        return True, "no_area_filter"
    query_area = _canonical(keyword)
    row_area = _row_area(row, *area_fields)
    if query_area and row_area:
        if query_area.casefold() == row_area.casefold():
            return True, "area_exact"
        if query_area.startswith("Surabaya ") and macro_area(query_area) and macro_area(query_area) == macro_area(row_area):
            return True, "area_macro"
    folded_keyword = _fold(keyword)
    if folded_keyword and folded_keyword in _fold(_row_text(row)):
        return True, "keyword"
    return False, "area_mismatch"


def _budget_ok(price: int | None, query: SearchQuery) -> bool:
    if query.budget_min is not None and (price is None or price < query.budget_min):
        return False
    if query.budget_max is not None and (price is None or price > query.budget_max):
        return False
    return True


def _timestamp(row: dict[str, Any]) -> str:
    for key in ("source_message_at", "updated_at", "created_at", "fresh_at"):
        if row.get(key):
            return str(row[key])
    return ""


def _duplicate_key(row: dict[str, Any], price: int | None) -> tuple[str, str]:
    for key in ("duplicate_group_key", "repost_group_key", "source_message_key", "listing_id", "id"):
        value = _clean(row.get(key))
        if value:
            return key, value
    return (
        "same_unit",
        "|".join(
            [
                _fold(row.get("agent_phone") or row.get("normalized_phone") or ""),
                _fold(_row_area(row) or ""),
                str(price or ""),
                _clean(row.get("land_size")),
                _clean(row.get("building_size")),
                _clean(row.get("bedrooms")),
                _clean(row.get("bathrooms")),
            ]
        ),
    )


def _collapse_duplicates(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    duplicate_count = 0
    for row in rows:
        key = _duplicate_key(row, row.get("_effective_price"))
        current = grouped.get(key)
        if current is None or _timestamp(row) >= _timestamp(current):
            if current is not None:
                duplicate_count += 1
            grouped[key] = row
        else:
            duplicate_count += 1
    return list(grouped.values()), duplicate_count


def _sold_keys(sold_comps: list[dict[str, Any]]) -> set[tuple[str, str]]:
    keys: set[tuple[str, str]] = set()
    for comp in sold_comps:
        source_listing_id = _clean(comp.get("source_listing_id") or comp.get("listing_id"))
        source_message_key = _clean(comp.get("source_listing_message_key") or comp.get("source_message_key"))
        suppression_key = _clean(comp.get("sold_suppression_key") or comp.get("suppression_key"))
        if source_listing_id:
            keys.add(("listing_id", source_listing_id))
        if source_message_key:
            keys.add(("source_message_key", source_message_key))
        if suppression_key.startswith("listing:"):
            keys.add(("listing_id", suppression_key.split(":", 1)[1]))
        if suppression_key.startswith("message:"):
            keys.add(("source_message_key", suppression_key.split(":", 1)[1]))
    return keys


def _sold_reason(row: dict[str, Any], sold_keys: set[tuple[str, str]]) -> str | None:
    status = _clean(row.get("status") or row.get("listing_status")).upper()
    if status == "SOLD":
        return "listing_status"
    for field, key_name in (("listing_id", "listing_id"), ("id", "listing_id"), ("source_message_key", "source_message_key")):
        value = _clean(row.get(field))
        if value and (key_name, value) in sold_keys:
            return key_name
    return None


def _active_deal_type_ok(row: dict[str, Any], query: SearchQuery) -> bool:
    deal_type = _clean(row.get("deal_type")).upper()
    if query.rent_intent:
        return deal_type in {"", "RENT", "BOTH"}
    return deal_type != "RENT"


def _serialize_listing(row: dict[str, Any], *, full_context: bool = False) -> dict[str, Any]:
    payload = dict(row)
    payload["effective_price"] = row.get("_effective_price")
    payload["match_basis"] = row.get("_match_basis")
    if not full_context:
        payload.pop("raw_post_text", None)
    elif row.get("raw_post_text"):
        payload["raw_context"] = row.get("raw_post_text")
    return {key: value for key, value in payload.items() if not str(key).startswith("_")}


def search_listings(listings: list[dict[str, Any]], raw_query: str = "", *, sold_comps: list[dict[str, Any]] | None = None, full_context: bool = False, include_sold: bool = False, limit: int = SEARCH_RESULT_LIMIT) -> dict[str, Any]:
    """Search listings with old UIOS-inspired budget, fallback, sold, and duplicate behavior."""

    query = parse_search_query(raw_query, full_context=full_context, include_sold=include_sold)
    sold_keys = _sold_keys(sold_comps or [])
    hidden_sold = 0

    def collect(keyword_override: str | None = None, fallback_label: str | None = None, fallback_reason: str | None = None) -> list[dict[str, Any]]:
        nonlocal hidden_sold
        matches: list[dict[str, Any]] = []
        for source in listings:
            row = dict(source)
            if not _active_deal_type_ok(row, query):
                continue
            price = _listing_price(row)
            if not _budget_ok(price, query):
                continue
            area_match, basis = _matches_area(row, query, keyword_override=keyword_override)
            if not area_match:
                continue
            sold_reason = _sold_reason(row, sold_keys)
            if sold_reason and not query.include_sold:
                hidden_sold += 1
                continue
            row["_effective_price"] = price
            row["_match_basis"] = basis
            if sold_reason:
                row["sold_comp_status"] = "SOLD_COMP"
                row["sold_comp_match_reason"] = sold_reason
            if fallback_label:
                row["fallback_label"] = fallback_label
                row["fallback_reason"] = fallback_reason
            matches.append(row)
        return matches

    exact_rows, duplicate_count = _collapse_duplicates(collect())
    exact_rows = sorted(exact_rows, key=lambda row: (_safe_int(row.get("_effective_price")) or 10**18, _timestamp(row)))
    merged = list(exact_rows)
    fallback_attempted: list[dict[str, Any]] = []
    query_area = _canonical(query.keyword)
    fallback_rules = _fallback_rules()
    if query_area in fallback_rules:
        min_results, steps = fallback_rules[query_area]
        if len(merged) < min_results:
            seen = {_duplicate_key(row, row.get("_effective_price")) for row in merged}
            for fallback_area, reason in steps:
                fallback_rows, fallback_dupes = _collapse_duplicates(collect(keyword_override=fallback_area, fallback_label=fallback_area, fallback_reason=reason))
                duplicate_count += fallback_dupes
                unique_rows = []
                for row in fallback_rows:
                    key = _duplicate_key(row, row.get("_effective_price"))
                    if key in seen:
                        continue
                    seen.add(key)
                    unique_rows.append(row)
                fallback_attempted.append({"label": fallback_area, "reason": reason, "result_count": len(unique_rows)})
                merged.extend(sorted(unique_rows, key=lambda row: (_safe_int(row.get("_effective_price")) or 10**18, _timestamp(row))))
                if len(merged) >= min_results:
                    break

    bounded = len(merged) > limit
    warnings = ["sold_comps_hidden_use_include_sold"] if hidden_sold else []
    if bounded:
        warnings.append("result_set_bounded")
    return {
        "query": query.as_dict(),
        "results": [_serialize_listing(row, full_context=query.full_context) for row in merged[:limit]],
        "summary": {
            "count": min(len(merged), limit),
            "total_matches": len(merged),
            "bounded": bounded,
            "limit": limit,
            "duplicate_collapsed": duplicate_count,
            "sold_hidden": hidden_sold,
            "fallback_used": bool(fallback_attempted),
            "fallback_attempted": fallback_attempted,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        },
        "warnings": warnings,
    }


def _budget_overlap(row_min: int | None, row_max: int | None, query: SearchQuery) -> bool:
    if query.budget_min is None and query.budget_max is None:
        return True
    effective_min = row_min if row_min is not None else row_max
    effective_max = row_max if row_max is not None else row_min
    if effective_min is None or effective_max is None:
        return False
    query_min = query.budget_min if query.budget_min is not None else 0
    query_max = query.budget_max if query.budget_max is not None else 10**18
    return effective_min <= query_max and effective_max >= query_min


def _request_type(value: Any) -> str:
    normalized = _clean(value).upper()
    if normalized in {"BUYER", "BUY", "SALE"}:
        return "BUYER"
    if normalized in {"RENTER", "RENT", "SEWA"}:
        return "RENTER"
    return "UNKNOWN"


def search_buyer_requests(
    requests: list[dict[str, Any]],
    raw_query: str = "",
    *,
    request_type: str | None = None,
    include_unknown: bool = False,
    limit: int = SEARCH_RESULT_LIMIT,
) -> dict[str, Any]:
    query = parse_search_query(raw_query)
    desired_type = _request_type(request_type or "BUYER")
    if request_type and _clean(request_type).upper() in {"ANY", "ALL"}:
        desired_type = "ANY"
    results: list[dict[str, Any]] = []
    for request in requests:
        row_type = _request_type(request.get("request_type") or request.get("type"))
        if desired_type != "ANY" and row_type != desired_type:
            if not (include_unknown and row_type == "UNKNOWN"):
                continue
        if not _budget_overlap(_safe_int(request.get("budget_min")), _safe_int(request.get("budget_max")), query):
            continue
        area_match, basis = _matches_area(request, query, area_fields=("preferred_area", "area", "raw_post_text", "raw_text", "notes"))
        if not area_match:
            continue
        row = dict(request)
        row["request_type"] = row_type
        row["match_basis"] = basis
        results.append(row)
    return {
        "query": query.as_dict() | {"request_type": desired_type, "include_unknown": include_unknown},
        "results": results[:limit],
        "summary": {"count": min(len(results), limit), "total_matches": len(results)},
    }


def search_sold_comps(sold_comps: list[dict[str, Any]], raw_query: str = "", *, limit: int = SEARCH_RESULT_LIMIT) -> dict[str, Any]:
    query = parse_search_query(raw_query)
    results: list[dict[str, Any]] = []
    for comp in sold_comps:
        price = _safe_int(comp.get("sold_price") or comp.get("price"))
        if not _budget_ok(price, query):
            continue
        area_match, basis = _matches_area(comp, query, area_fields=("canonical_area", "area", "cluster_or_title", "raw_post_text", "notes"))
        if not area_match:
            continue
        row = dict(comp)
        row["match_basis"] = basis
        results.append(row)
    return {"query": query.as_dict(), "results": results[:limit], "summary": {"count": min(len(results), limit), "total_matches": len(results), "source": "sold_comps_only"}}
