from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


BUDGET_RANGE_SEPARATOR_PATTERN = re.compile(r"\s*(?:-|–|—|sampai|sd|s/d|to)\s*", re.IGNORECASE)
BUDGET_UNIT_PATTERN = re.compile(r"(?:jt|juta|miliar|milyar|m|b)\b", re.IGNORECASE)
BUDGET_TOKEN_PATTERN = re.compile(
    r"^\s*(?:rp|idr)?\s*\d+(?:[.,]\d+)?\s*(?:jt|juta|miliar|milyar|m|b)?\s*$",
    re.IGNORECASE,
)
TOKEN_RE = re.compile(r"(?:rp|idr)?\s*(?P<number>\d+(?:[.,]\d+)?)\s*(?P<unit>jt|juta|miliar|milyar|m|b)?", re.IGNORECASE)
CEILING_RE = re.compile(r"\b(?:under|below|max|maks|maksimal|di bawah|dibawah|kurang dari)\s+", re.IGNORECASE)


@dataclass(frozen=True)
class PropertyBudgetRange:
    """Old UIOS-compatible property budget range result."""

    budget_min: int | None
    budget_max: int | None
    normalized_label: str
    parse_confidence: str
    parse_reason: str
    matched_text: str
    remaining_query_text: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "budget_min": self.budget_min,
            "budget_max": self.budget_max,
            "normalized_label": self.normalized_label,
            "parse_confidence": self.parse_confidence,
            "parse_reason": self.parse_reason,
            "matched_text": self.matched_text,
            "remaining_query_text": self.remaining_query_text,
        }


@dataclass(frozen=True)
class BudgetParseResult:
    min_value: int | None
    max_value: int | None
    currency: str = "IDR"
    confidence: str = "low"
    matched_text: str = ""
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "min_value": self.min_value,
            "max_value": self.max_value,
            "currency": self.currency,
            "confidence": self.confidence,
            "matched_text": self.matched_text,
            "warnings": list(self.warnings),
        }


def _clean_token(raw: str) -> str:
    text = (raw or "").strip().casefold()
    text = re.sub(r"^(?:rp|idr)\s*", "", text)
    text = re.sub(r"\s*(?:rp|idr)$", "", text)
    return re.sub(r"\s+", "", text)


def _number_from_text(number_text: str) -> float | None:
    cleaned = re.sub(r"\s+", "", number_text.strip())
    if not cleaned:
        return None
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", cleaned):
        return float(re.sub(r"[,.]", "", cleaned))
    if not re.fullmatch(r"\d+(?:[.,]\d+)?", cleaned):
        return None
    try:
        return float(cleaned.replace(",", "."))
    except ValueError:
        return None


def parse_property_budget_amount(raw: Any, *, require_unit: bool = False) -> int | None:
    """Parse Indonesian property budget amounts using old UIOS semantics.

    Ported from local UIOS behavior; the old repo remains reference-only.
    Unitless numbers >=100 are interpreted as juta, smaller values as miliar.
    """

    text = _clean_token(str(raw if raw is not None else ""))
    if not text:
        return None
    match = re.fullmatch(r"(?P<number>\d+(?:[.,]\d+)?)(?P<unit>jt|juta|miliar|milyar|m|b)?", text, flags=re.IGNORECASE)
    if not match:
        digits = re.sub(r"\D", "", text)
        if digits and len(digits) >= 7:
            return int(digits)
        return None
    number = _number_from_text(match.group("number"))
    if number is None:
        return None
    unit = (match.group("unit") or "").casefold()
    digits = re.sub(r"\D", "", match.group("number"))
    if not unit and digits and len(digits) >= 7:
        return int(digits)
    if require_unit and not unit:
        return None
    if unit in {"jt", "juta"}:
        multiplier = 1_000_000
    elif unit in {"miliar", "milyar", "m", "b"}:
        multiplier = 1_000_000_000
    else:
        multiplier = 1_000_000 if number >= 100 else 1_000_000_000
    return int(round(number * multiplier))


def _has_explicit_unit(raw: str) -> bool:
    return bool(BUDGET_UNIT_PATTERN.search(raw or ""))


def _explicit_unit(raw: str) -> str:
    match = BUDGET_UNIT_PATTERN.search(raw or "")
    return match.group(0).casefold() if match else ""


def _compact_amount(value: int | None) -> str:
    if value is None:
        return ""
    if value >= 1_000_000_000:
        number = value / 1_000_000_000
        suffix = "M"
    else:
        number = value / 1_000_000
        suffix = "jt"
    if float(number).is_integer():
        return f"{int(number)}{suffix}"
    return f"{number:.2f}".rstrip("0").rstrip(".") + suffix


def _normalized_label(budget_min: int | None, budget_max: int | None) -> str:
    if budget_min is None and budget_max is None:
        return ""
    if budget_min is not None and budget_max is not None and budget_min != budget_max:
        return f"{_compact_amount(budget_min)}-{_compact_amount(budget_max)}"
    return _compact_amount(budget_min if budget_min is not None else budget_max)


def parse_property_budget_range(raw: Any, *, require_unit: bool = False) -> PropertyBudgetRange | None:
    """Parse a single amount/range with the old UIOS query contract."""

    text = str(raw if raw is not None else "").strip()
    if not text:
        return None
    parts = [part.strip() for part in BUDGET_RANGE_SEPARATOR_PATTERN.split(text, maxsplit=1)]
    if len(parts) == 1:
        if require_unit and not _has_explicit_unit(parts[0]):
            return None
        amount = parse_property_budget_amount(parts[0])
        if amount is None:
            return None
        return PropertyBudgetRange(
            budget_min=amount,
            budget_max=amount,
            normalized_label=_normalized_label(amount, amount),
            parse_confidence="high",
            parse_reason="single_budget_amount",
            matched_text=text,
        )
    left, right = parts[0], parts[1]
    if not left or not right:
        return None
    if require_unit and not (_has_explicit_unit(left) or _has_explicit_unit(right)):
        return None
    right_unit = _explicit_unit(right)
    if not _has_explicit_unit(left) and right_unit in {"jt", "juta"}:
        budget_min = parse_property_budget_amount(f"{left}jt")
    else:
        budget_min = parse_property_budget_amount(left)
    budget_max = parse_property_budget_amount(right)
    if budget_min is None or budget_max is None:
        return None
    if budget_min > budget_max:
        budget_min, budget_max = budget_max, budget_min
    return PropertyBudgetRange(
        budget_min=budget_min,
        budget_max=budget_max,
        normalized_label=_normalized_label(budget_min, budget_max),
        parse_confidence="high",
        parse_reason="indonesian_property_range",
        matched_text=text,
    )


def parse_property_budget_token(raw: Any) -> PropertyBudgetRange | None:
    text = str(raw if raw is not None else "").strip()
    if not text:
        return None
    if not BUDGET_TOKEN_PATTERN.fullmatch(text):
        parts = [part.strip() for part in BUDGET_RANGE_SEPARATOR_PATTERN.split(text, maxsplit=1)]
        if len(parts) != 2 or not all(BUDGET_TOKEN_PATTERN.fullmatch(part) for part in parts):
            return None
    return parse_property_budget_range(text, require_unit=True)


def extract_budget_range_from_command(raw_query: str) -> PropertyBudgetRange | None:
    tokens = [token.strip(" ,") for token in re.split(r"\s+", (raw_query or "").strip()) if token.strip(" ,")]
    for index in range(len(tokens) - 1, -1, -1):
        parsed = parse_property_budget_token(tokens[index])
        if parsed is None:
            continue
        remaining = tokens[:index] + tokens[index + 1 :]
        return PropertyBudgetRange(
            budget_min=parsed.budget_min,
            budget_max=parsed.budget_max,
            normalized_label=parsed.normalized_label,
            parse_confidence=parsed.parse_confidence,
            parse_reason=parsed.parse_reason,
            matched_text=parsed.matched_text,
            remaining_query_text=re.sub(r"\s+", " ", " ".join(remaining)).strip(),
        )
    return None


def _amount(token: str, *, inherited_unit: str | None = None, rent_context: bool = False, range_right_unit: str | None = None) -> tuple[int | None, str | None, list[str]]:
    match = TOKEN_RE.fullmatch(token.strip())
    if not match:
        return None, inherited_unit, []
    explicit_unit = (match.group("unit") or "").casefold()
    number = _number_from_text(match.group("number"))
    if number is None:
        return None, inherited_unit, []
    unit = (explicit_unit or inherited_unit or "").casefold()
    warnings: list[str] = []
    inherited = (inherited_unit or "").casefold()
    if not explicit_unit and inherited in {"m", "miliar", "milyar", "b"} and number >= 100:
        amount = int(round(number * 1_000_000))
        unit = "jt"
        warnings.append("left_range_number_interpreted_as_juta")
    elif explicit_unit or inherited_unit:
        amount = parse_property_budget_amount(f"{match.group('number')}{unit}", require_unit=False)
    elif not explicit_unit and not inherited_unit and rent_context and number < 100:
        amount = int(round(number * 1_000_000))
        unit = "jt"
    else:
        amount = parse_property_budget_amount(token, require_unit=False)
        if not explicit_unit and not inherited_unit and number < 100:
            unit = "m"
            warnings.append("missing_unit_interpreted_as_miliar")
        elif not explicit_unit and not inherited_unit and number >= 100:
            unit = "jt"
    if amount is None:
        return None, inherited_unit, warnings
    if not unit:
        unit = "absolute"
    return amount, unit, warnings


def _find_budget_fragment(text: str) -> str | None:
    range_re = re.compile(
        r"(?:rp|idr)?\s*\d+(?:[.,]\d+)?\s*(?:jt|juta|miliar|milyar|m|b)?\s*(?:-|–|—|sampai|sd|s/d|to)\s*(?:rp|idr)?\s*\d+(?:[.,]\d+)?\s*(?:jt|juta|miliar|milyar|m|b)?",
        re.IGNORECASE,
    )
    match = range_re.search(text)
    if match:
        return match.group(0)
    single_re = re.compile(r"(?:under|below|max|maks|maksimal|di bawah|dibawah|kurang dari)?\s*(?:rp|idr)?\s*\d+(?:[.,]\d+)?\s*(?:jt|juta|miliar|milyar|m|b)\b", re.IGNORECASE)
    match = single_re.search(text)
    return match.group(0) if match else None


def parse_budget(raw: object, *, rent_context: bool = False) -> BudgetParseResult:
    text = str(raw or "").strip()
    if not text:
        return BudgetParseResult(None, None, warnings=["empty_budget"])

    fragment = _find_budget_fragment(text) or text
    ceiling = bool(CEILING_RE.search(fragment))
    fragment = CEILING_RE.sub("", fragment).strip()
    parts = [part.strip() for part in BUDGET_RANGE_SEPARATOR_PATTERN.split(fragment, maxsplit=1)]
    warnings: list[str] = []
    if re.search(r"\b(?:sewa|rent|kontrak|tahunan|tahun)\b", text, re.IGNORECASE):
        warnings.append("rent_or_yearly_context_check_required")

    if len(parts) == 1:
        value, unit, amount_warnings = _amount(parts[0], rent_context=rent_context)
        warnings.extend(amount_warnings)
        if value is None:
            return BudgetParseResult(None, None, matched_text=fragment, warnings=["budget_not_parsed"])
        if ceiling:
            return BudgetParseResult(None, value, confidence="high", matched_text=fragment, warnings=warnings + ["ceiling_budget"])
        confidence = "high" if unit else "medium"
        return BudgetParseResult(value, value, confidence=confidence, matched_text=fragment, warnings=warnings)

    left, right = parts
    right_unit_match = TOKEN_RE.fullmatch(right)
    inherited_unit = right_unit_match.group("unit") if right_unit_match and right_unit_match.group("unit") else None
    low, _, low_warnings = _amount(left, inherited_unit=inherited_unit, rent_context=rent_context, range_right_unit=inherited_unit.casefold() if inherited_unit else None)
    high, _, high_warnings = _amount(right, rent_context=rent_context)
    warnings.extend(low_warnings)
    warnings.extend(high_warnings)
    if low is None or high is None:
        return BudgetParseResult(None, None, matched_text=fragment, warnings=["budget_range_not_parsed"])
    if low > high:
        low, high = high, low
        warnings.append("range_reordered")
    return BudgetParseResult(low, high, confidence="high", matched_text=fragment, warnings=warnings)
