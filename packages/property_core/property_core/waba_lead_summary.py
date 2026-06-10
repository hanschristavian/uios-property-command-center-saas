from __future__ import annotations

import re
from typing import Any

from .area_normalizer import normalize_area
from .budget_parser import parse_property_budget_range


WABA_BUDGET_RANGE_PATTERN = re.compile(
    r"((?:rp|idr)?\s*\d+(?:[.,]\d+)?\s*(?:jt|juta|miliar|milyar|m|b)?\s*(?:-|–|—|sampai|sd|s/d|to)\s*(?:rp|idr)?\s*\d+(?:[.,]\d+)?\s*(?:jt|juta|miliar|milyar|m|b)\b)",
    re.IGNORECASE,
)
WABA_BUDGET_TOKEN_PATTERN = re.compile(r"((?:rp|idr)?\s*\d+(?:[.,]\d+)?\s*(?:jt|juta|miliar|milyar|m|b)\b)", re.IGNORECASE)
WABA_BUDGET_AMBIGUOUS_TOKEN_PATTERN = re.compile(
    r"\b(?:budget|harga)\s*(?:sekitar|kisaran|di\s+kisaran)?\s*((?:rp|idr)?\s*\d+(?:[.,]\d+)?)\b",
    re.IGNORECASE,
)


def _text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


def _message_text(item: Any) -> str:
    if isinstance(item, dict):
        return _text(item.get("message_text") or item.get("body") or item.get("text"))
    return _text(item)


def _message_direction(item: Any) -> str:
    if isinstance(item, dict):
        return _text(item.get("direction")).casefold()
    return "inbound"


def _compact_budget_amount(value: int | None) -> str:
    if value is None:
        return ""
    if value >= 1_000_000_000:
        number = value / 1_000_000_000
        suffix = "B"
    else:
        number = value / 1_000_000
        suffix = "jt"
    if float(number).is_integer():
        return f"{int(number)}{suffix}"
    return f"{number:.2f}".rstrip("0").rstrip(".") + suffix


def _budget_display(raw: str, budget_min: int | None, budget_max: int | None) -> tuple[str, bool]:
    if budget_min is None and budget_max is None:
        return "", False
    if budget_min is not None and budget_max is not None and budget_min != budget_max:
        return f"{_compact_budget_amount(budget_min)}-{_compact_budget_amount(budget_max)}", False
    return _compact_budget_amount(budget_min if budget_min is not None else budget_max), False


def _budget_display_text(raw: str, label: str) -> str:
    compact_raw = re.sub(r"\s+", "", str(raw or "").strip())
    if compact_raw and re.fullmatch(r"(?:rp|idr)?\d+(?:[.,]\d+)?m(?:[-–]?an)?", compact_raw, re.IGNORECASE):
        return compact_raw
    return label


def _extract_ambiguous_budget(text: str) -> dict[str, Any] | None:
    for match in WABA_BUDGET_AMBIGUOUS_TOKEN_PATTERN.finditer(text or ""):
        raw = match.group(1).strip()
        tail = str(text or "")[match.end(1) : match.end(1) + 12]
        if re.match(r"\s*(?:jt|juta|miliar|milyar|m|b)\b", tail, re.IGNORECASE):
            continue
        label = raw.replace(".", ",")
        return {
            "budget_min": None,
            "budget_max": None,
            "budget_label": label,
            "budget_uncertain": True,
            "matched_text": raw,
            "budget_display_text": label,
        }
    return None


def extract_waba_budget(text: str) -> dict[str, Any]:
    # Ported from local UIOS WABA summary behavior; old repo remains reference-only.
    for pattern in (WABA_BUDGET_RANGE_PATTERN, WABA_BUDGET_TOKEN_PATTERN):
        for match in pattern.finditer(text or ""):
            raw = match.group(1).strip()
            parsed = parse_property_budget_range(raw, require_unit=True)
            if parsed is None:
                continue
            label, uncertain = _budget_display(raw, parsed.budget_min, parsed.budget_max)
            return {
                "budget_min": parsed.budget_min,
                "budget_max": parsed.budget_max,
                "budget_label": label,
                "budget_uncertain": uncertain,
                "matched_text": raw,
                "budget_display_text": _budget_display_text(raw, label),
            }
    ambiguous = _extract_ambiguous_budget(text)
    if ambiguous:
        return ambiguous
    return {"budget_min": None, "budget_max": None, "budget_label": "", "budget_uncertain": False, "matched_text": "", "budget_display_text": ""}


def _intent_label(text: str) -> str:
    lowered = str(text or "").casefold()
    if re.search(r"\b(?:cari\s+)?apartemen\b", lowered):
        return "Apartment search"
    if re.search(r"\b(?:cari\s+)?ruko\b", lowered):
        return "Ruko search"
    if re.search(r"\b(?:cari\s+)?(?:kavling|tanah)\b", lowered):
        return "Land/kavling search"
    if re.search(r"\b(?:cari\s+)?rumah\b", lowered):
        return "House search"
    return ""


def _property_type(text: str) -> str:
    lowered = str(text or "").casefold()
    if "ruko" in lowered:
        return "ruko"
    if "apart" in lowered:
        return "apartment"
    if "kavling" in lowered or "tanah" in lowered:
        return "land"
    if "rumah" in lowered or "house" in lowered:
        return "house"
    return ""


def _financing_label(text: str) -> str:
    lowered = str(text or "").casefold()
    if re.search(r"\bkpr\b|cicilan|kredit", lowered):
        return "KPR"
    if re.search(r"\bcash\b|tunai", lowered):
        return "cash"
    return ""


def _use_case(text: str) -> str:
    lowered = str(text or "").casefold()
    if re.search(r"\b(invest|investasi)\b", lowered):
        return "investment"
    if re.search(r"\b(own use|pakai sendiri|tinggal|ditempati)\b", lowered):
        return "own_use"
    return ""


def _timeline(text: str) -> str:
    lowered = str(text or "").casefold()
    match = re.search(r"(\d+)\s*(bulan|minggu|hari)", lowered)
    if match:
        unit = {"bulan": "months", "minggu": "weeks", "hari": "days"}[match.group(2)]
        return f"{match.group(1)}_{unit}"
    if re.search(r"\b(urgent|cepat|minggu ini|asap)\b", lowered):
        return "urgent"
    if "tahun" in lowered:
        return "this_year"
    return ""


def _asks_listing(text: str) -> bool:
    lowered = str(text or "").casefold()
    return bool(re.search(r"apa\s+ada\s+listing|listing(?:nya)?|ada\s+(?:opsi|unit|rumah)", lowered))


def suggest_waba_reply(summary: dict[str, Any]) -> str:
    area = str(summary.get("area_label") or "").strip()
    budget = str(summary.get("budget_label") or "").strip()
    budget_display = str(summary.get("budget_display_text") or budget).strip()
    budget_matched = str(summary.get("budget_matched_text") or "").strip()
    budget_known = bool(budget) and not bool(summary.get("budget_uncertain"))
    financing = str(summary.get("financing_label") or "").strip()
    asks_listing = bool(summary.get("asks_listing"))
    if bool(summary.get("budget_uncertain")) and budget_matched:
        if area:
            return f"Makasih kak. Untuk area {area}, budget {budget_matched} ini maksudnya sekitar 1,5 miliar ya kak? Rencananya KPR atau cash?"
        return f"Makasih kak. Budget {budget_matched} ini maksudnya sekitar 1,5 miliar ya kak? Area mana yang paling diprioritaskan?"
    if area and not budget_known:
        return f"Makasih kak. Untuk area {area}, boleh saya tahu budgetnya di kisaran berapa? Rencananya KPR atau cash?"
    if budget_known and not area:
        return f"Makasih kak. Untuk budget sekitar {budget_display}, area mana yang paling diprioritaskan? Rumahnya untuk ditempati sendiri atau investasi?"
    if area and budget_known and asks_listing:
        return f"Untuk area {area} budget sekitar {budget_display} ada beberapa opsi yang bisa saya cekkan kak. Boleh saya tahu preferensi kamar, luas tanah, dan rencana pembayarannya KPR atau cash?"
    if area and budget_known and financing:
        return f"Siap kak, saya bantu cekkan pilihan yang cocok di {area} dengan budget sekitar {budget_display}. Rencana belinya dalam waktu dekat atau masih survei dulu?"
    if area and budget_known:
        return f"Siap kak, untuk area {area} budget sekitar {budget_display} saya bantu cekkan. Rencana belinya untuk ditempati sendiri atau investasi? Dan pembayarannya KPR atau cash?"
    return "Makasih kak. Boleh saya konfirmasi dulu area, budget, timeline, dan rencana pembayarannya?"


def build_waba_lead_summary(messages: list[Any]) -> dict[str, Any]:
    inbound_messages = [item for item in messages if _message_direction(item) != "outbound"]
    combined_text = " ".join(_message_text(item) for item in inbound_messages[-5:]).strip()
    area_result = normalize_area(combined_text) if combined_text else None
    area_label = area_result.canonical_area if area_result else ""
    budget = extract_waba_budget(combined_text)
    intent_label = _intent_label(combined_text)
    financing_label = _financing_label(combined_text)
    timeline = _timeline(combined_text)
    property_type = _property_type(combined_text)
    use_case = _use_case(combined_text)
    asks_listing = _asks_listing(combined_text)
    missing_fields = []
    if not intent_label:
        missing_fields.append("intent")
    if not area_label:
        missing_fields.append("area")
    if not budget.get("budget_label") or budget.get("budget_uncertain"):
        missing_fields.append("budget")
    if not financing_label:
        missing_fields.append("financing")
    if not timeline:
        missing_fields.append("timeline")
    if area_label and budget.get("budget_label") and not budget.get("budget_uncertain"):
        next_step = "confirm timeline and financing"
    elif area_label:
        next_step = "qualify budget, timeline, and financing"
    elif budget.get("budget_label"):
        next_step = "qualify area, timeline, and financing"
    else:
        next_step = "qualify property type, area, budget, timeline, and financing"
    summary = {
        "available": bool(intent_label or area_label or budget.get("budget_label")),
        "status_label": "Needs qualification" if missing_fields else "Qualified basics",
        "intent_label": intent_label,
        "property_type": property_type,
        "area_label": area_label or "",
        "area_confidence": area_result.confidence if area_result else "",
        "area_warning": ",".join(area_result.warnings) if area_result and area_result.warnings else "",
        "budget_label": budget.get("budget_label") or "",
        "budget_min": budget.get("budget_min"),
        "budget_max": budget.get("budget_max"),
        "budget_uncertain": bool(budget.get("budget_uncertain")),
        "budget_matched_text": budget.get("matched_text") or "",
        "budget_display_text": budget.get("budget_display_text") or budget.get("budget_label") or "",
        "financing_label": financing_label,
        "timeline": timeline,
        "use_case": use_case,
        "asks_listing": asks_listing,
        "missing_fields": missing_fields,
        "next_step": next_step,
        "source": "deterministic",
        "outbound_sent": False,
        "llm_called": False,
    }
    summary["suggested_reply"] = suggest_waba_reply(summary)
    return summary
