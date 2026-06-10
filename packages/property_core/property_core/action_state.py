from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta, timezone
from typing import Any


ALLOWED_ACTION_TYPES = {"followup", "survey_followup", "reactivation", "match", "waba_reply", "other"}
ACTION_TYPE_ALIASES = {
    "": "other",
    "survey": "survey_followup",
    "survey_follow-up": "survey_followup",
    "follow_up": "followup",
    "follow-up": "followup",
    "waba": "waba_reply",
    "waba_reply": "waba_reply",
}
ALLOWED_STATUSES = {"done", "snoozed", "nurture", "closed_lost", "suppressed", "not_buying_this_year"}
SUPPRESSING_STATUSES = set(ALLOWED_STATUSES)


def clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


def parse_dt(value: Any) -> datetime | None:
    text = clean_text(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def normalized_phone(value: Any) -> str:
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    return digits


def normalized_name(value: Any) -> str:
    return clean_text(value).casefold()


def normalize_action_type(value: Any) -> str:
    action_type = clean_text(value).casefold()
    action_type = ACTION_TYPE_ALIASES.get(action_type, action_type)
    return action_type if action_type in ALLOWED_ACTION_TYPES else "other"


def contact_keys(item: dict[str, Any]) -> list[str]:
    keys: list[str] = []
    record_id = clean_text(item.get("record_id") or item.get("contact_id") or item.get("lead_id") or item.get("lead_ref"))
    if record_id:
        keys.append(f"record:{record_id.casefold()}")
    phone = normalized_phone(item.get("phone_wa") or item.get("phone") or item.get("normalized_phone"))
    if phone:
        keys.append(f"phone:{phone}")
    name = normalized_name(item.get("contact_name") or item.get("lead_name") or item.get("display_name"))
    if name:
        keys.append(f"name:{name}")
    return list(dict.fromkeys(keys))


def stable_action_id(item: dict[str, Any], action_type: str, trigger_context: str = "") -> str:
    # Ported from local UIOS behavior; old repo remains reference-only.
    record_id = clean_text(item.get("record_id") or item.get("contact_id") or item.get("lead_id"))
    phone = normalized_phone(item.get("phone_wa") or item.get("phone") or item.get("normalized_phone"))
    name = normalized_name(item.get("contact_name") or item.get("lead_name") or item.get("display_name"))
    if record_id:
        contact_part = f"record_{record_id}"
    elif phone:
        contact_part = f"phone_{phone}"
    else:
        contact_part = f"name_{name or 'unknown'}"
    contact_part = re.sub(r"[^a-zA-Z0-9_]+", "_", contact_part).strip("_")[:72] or "unknown"
    source = "|".join(
        clean_text(value)
        for value in (
            trigger_context,
            item.get("source"),
            item.get("reason"),
            item.get("priority_reason"),
            item.get("next_action_note"),
            item.get("last_followup_at"),
            item.get("last_survey_at"),
            item.get("next_reminder_at"),
        )
        if clean_text(value)
    )
    digest = hashlib.sha256(source.encode("utf-8")).hexdigest()[:12]
    safe_action = re.sub(r"[^a-zA-Z0-9_]+", "_", clean_text(action_type).casefold()) or "action"
    return f"pact_{contact_part}_{safe_action}_{digest}"


def suppress_until_for_outcome(outcome: str, *, now: datetime | None = None) -> tuple[str, str, datetime | None]:
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    normalized = clean_text(outcome).casefold()
    if normalized == "done":
        return "done", "done", None
    if normalized == "snooze_7":
        return "snoozed", "snooze_7", current + timedelta(days=7)
    if normalized == "snooze_30":
        return "snoozed", "snooze_30", current + timedelta(days=30)
    if normalized == "nurture_90":
        return "nurture", "nurture_90", current + timedelta(days=90)
    if normalized == "not_buying_this_year":
        return "not_buying_this_year", "not_buying_this_year", datetime(current.year + 1, 1, 1, tzinfo=current.tzinfo)
    if normalized == "closed_lost":
        return "closed_lost", "closed_lost", None
    if normalized in ALLOWED_STATUSES:
        return normalized, normalized, None
    raise ValueError("unsupported_property_action_outcome")


def suppression_for_item(item: dict[str, Any], *, action_id: str, status_rows: list[dict[str, Any]], now: datetime | None = None) -> dict[str, Any]:
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    keys = set(contact_keys(item))
    rows = sorted(status_rows, key=lambda row: str(row.get("updated_at") or row.get("created_at") or ""), reverse=True)
    for row in rows:
        status = clean_text(row.get("status")).casefold()
        if status not in SUPPRESSING_STATUSES:
            continue
        exact = clean_text(row.get("action_id")) == clean_text(action_id)
        row_keys = set(str(key) for key in row.get("contact_keys", []) if key)
        contact_match = bool(keys.intersection(row_keys))
        if not exact and not (contact_match and status in SUPPRESSING_STATUSES):
            continue
        until_dt = parse_dt(row.get("suppress_until"))
        if status in {"snoozed", "nurture", "not_buying_this_year"} and until_dt is not None and until_dt <= current:
            continue
        return {
            "suppressed": True,
            "status": status,
            "reason": clean_text(row.get("reason")),
            "outcome": clean_text(row.get("outcome")),
            "suppress_until": clean_text(row.get("suppress_until")),
            "updated_at": clean_text(row.get("updated_at") or row.get("created_at")),
            "action_id": clean_text(row.get("action_id")),
            "source": clean_text(row.get("source")),
        }
    return {
        "suppressed": False,
        "status": "none",
        "reason": "",
        "outcome": "",
        "suppress_until": "",
        "updated_at": "",
        "action_id": action_id,
        "source": "",
    }
