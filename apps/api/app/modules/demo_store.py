from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from uuid import uuid4


ORG_ID = "00000000-0000-0000-0000-000000000001"
BRANCH_EAST = "00000000-0000-0000-0000-000000000011"
BRANCH_WEST = "00000000-0000-0000-0000-000000000012"
ACTOR_ID = "00000000-0000-0000-0000-000000000101"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(delta_hours: int = 0) -> str:
    return (_now() + timedelta(hours=delta_hours)).isoformat()


STORE: dict[str, list[dict]] = {
    "organizations": [{"id": ORG_ID, "name": "UIOS Demo Realty", "slug": "uios-demo-realty", "status": "ACTIVE"}],
    "branches": [
        {"id": BRANCH_EAST, "organization_id": ORG_ID, "name": "Surabaya Timur", "city": "Surabaya", "status": "ACTIVE"},
        {"id": BRANCH_WEST, "organization_id": ORG_ID, "name": "Surabaya Barat", "city": "Surabaya", "status": "ACTIVE"},
    ],
    "users": [
        {"id": ACTOR_ID, "organization_id": ORG_ID, "full_name": "Ayu Manager", "email": "ayu.manager@example.test", "role": "BRANCH_MANAGER", "branch_id": BRANCH_EAST},
        {"id": "00000000-0000-0000-0000-000000000102", "organization_id": ORG_ID, "full_name": "Bima Agent", "email": "bima@example.test", "role": "AGENT", "branch_id": BRANCH_EAST},
        {"id": "00000000-0000-0000-0000-000000000103", "organization_id": ORG_ID, "full_name": "Citra Agent", "email": "citra@example.test", "role": "AGENT", "branch_id": BRANCH_EAST},
        {"id": "00000000-0000-0000-0000-000000000104", "organization_id": ORG_ID, "full_name": "Dimas Agent", "email": "dimas@example.test", "role": "AGENT", "branch_id": BRANCH_WEST},
        {"id": "00000000-0000-0000-0000-000000000105", "organization_id": ORG_ID, "full_name": "Eka Admin", "email": "eka@example.test", "role": "HQ_ADMIN", "branch_id": None},
    ],
    "contacts": [
        {"id": "00000000-0000-0000-0000-000000000201", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "display_name": "Arif Eastern", "normalized_phone": "+628133000001", "source": "META_LEAD"},
        {"id": "00000000-0000-0000-0000-000000000202", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "display_name": "Julius Eastern", "normalized_phone": "+628133000002", "source": "WABA"},
        {"id": "00000000-0000-0000-0000-000000000203", "organization_id": ORG_ID, "branch_id": BRANCH_WEST, "display_name": "Yustisia", "normalized_phone": "+628133000003", "source": "BROKER_GROUP_EXPORT"},
    ],
    "leads": [
        {"id": "00000000-0000-0000-0000-000000000301", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "contact_id": "00000000-0000-0000-0000-000000000201", "owner_id": "00000000-0000-0000-0000-000000000102", "lifecycle_stage": "QUALIFYING", "status": "HOT", "score": 86, "next_action_at": _iso(-2), "notes": "Needs WABA reply review"},
        {"id": "00000000-0000-0000-0000-000000000302", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "contact_id": "00000000-0000-0000-0000-000000000202", "owner_id": "00000000-0000-0000-0000-000000000103", "lifecycle_stage": "SURVEY", "status": "WARM", "score": 72, "next_action_at": _iso(3), "notes": "Survey today"},
        {"id": "00000000-0000-0000-0000-000000000303", "organization_id": ORG_ID, "branch_id": BRANCH_WEST, "contact_id": "00000000-0000-0000-0000-000000000203", "owner_id": "00000000-0000-0000-0000-000000000104", "lifecycle_stage": "NEW", "status": "COLD", "score": 41, "next_action_at": None, "notes": "Missing budget confirmation"},
    ],
    "listings": [
        {"id": "00000000-0000-0000-0000-000000000401", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "title": "Rumah Mulyosari siap huni", "area": "Mulyosari", "price": 1_300_000_000, "property_type": "house", "land_size": 120, "building_size": 90, "bedrooms": 3, "bathrooms": 2, "status": "ACTIVE"},
        {"id": "00000000-0000-0000-0000-000000000402", "organization_id": ORG_ID, "branch_id": BRANCH_WEST, "title": "Rumah Wiyung cluster", "area": "Wiyung", "price": 1_450_000_000, "property_type": "house", "land_size": 105, "building_size": 88, "bedrooms": 3, "bathrooms": 2, "status": "ACTIVE"},
        {"id": "00000000-0000-0000-0000-000000000403", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "title": "Ruko Kenjeran komersial", "area": "Kenjeran", "price": 2_200_000_000, "property_type": "ruko", "land_size": 80, "building_size": 160, "bedrooms": 0, "bathrooms": 2, "status": "ACTIVE"},
    ],
    "buyer_requests": [
        {"id": "00000000-0000-0000-0000-000000000501", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "contact_id": "00000000-0000-0000-0000-000000000201", "budget_min": 900_000_000, "budget_max": 1_500_000_000, "preferred_area": "Mulyosari", "property_type": "house", "timeline": "urgent", "financing": "kpr", "status": "OPEN"},
        {"id": "00000000-0000-0000-0000-000000000502", "organization_id": ORG_ID, "branch_id": BRANCH_WEST, "contact_id": "00000000-0000-0000-0000-000000000203", "budget_min": 1_000_000_000, "budget_max": 1_600_000_000, "preferred_area": "Wiyung", "property_type": "house", "timeline": "this_quarter", "financing": "cash", "status": "OPEN"},
    ],
    "matches": [],
    "sold_comps": [
        {"id": "00000000-0000-0000-0000-000000000601", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "area": "Mulyosari", "sold_price": 1_450_000_000, "property_type": "house"},
        {"id": "00000000-0000-0000-0000-000000000602", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "area": "Mulyosari", "sold_price": 1_500_000_000, "property_type": "house"},
        {"id": "00000000-0000-0000-0000-000000000603", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "area": "Mulyosari", "sold_price": 1_420_000_000, "property_type": "house"},
    ],
    "tasks": [
        {"id": "00000000-0000-0000-0000-000000000701", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "title": "Follow up Arif Eastern", "assigned_user_id": "00000000-0000-0000-0000-000000000102", "task_type": "FOLLOW_UP", "due_at": _iso(-1), "status": "OPEN"},
        {"id": "00000000-0000-0000-0000-000000000702", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "title": "Survey Julius Eastern", "assigned_user_id": "00000000-0000-0000-0000-000000000103", "task_type": "SURVEY", "due_at": _iso(2), "status": "OPEN"},
    ],
    "appointments": [],
    "conversations": [
        {"id": "00000000-0000-0000-0000-000000000801", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "contact_id": "00000000-0000-0000-0000-000000000201", "channel": "WABA", "status": "NEEDS_REPLY", "latest_message_at": _iso(-1)}
    ],
    "messages": [
        {"id": "00000000-0000-0000-0000-000000000811", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "conversation_id": "00000000-0000-0000-0000-000000000801", "direction": "INBOUND", "body": "Kak ada rumah Mulyosari 1.5M?", "status": "RECEIVED"}
    ],
    "message_drafts": [
        {"id": "00000000-0000-0000-0000-000000000821", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "conversation_id": "00000000-0000-0000-0000-000000000801", "body": "Ada beberapa opsi Mulyosari. Saya cekkan yang paling cocok dulu ya.", "status": "WAITING_APPROVAL"}
    ],
    "approvals": [
        {"id": "00000000-0000-0000-0000-000000000831", "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "entity_type": "message_draft", "entity_id": "00000000-0000-0000-0000-000000000821", "status": "WAITING_APPROVAL"}
    ],
    "audit_logs": [],
}


def list_items(name: str, organization_id: str) -> list[dict]:
    return [deepcopy(row) for row in STORE.get(name, []) if row.get("organization_id", organization_id) == organization_id]


def get_item(name: str, item_id: str, organization_id: str) -> dict | None:
    for row in STORE.get(name, []):
        if row.get("id") == item_id and row.get("organization_id", organization_id) == organization_id:
            return deepcopy(row)
    return None


def add_item(name: str, payload: dict, organization_id: str, actor_id: str | None, branch_id: str | None = None) -> dict:
    row = deepcopy(payload)
    row.setdefault("id", str(uuid4()))
    row["organization_id"] = organization_id
    if branch_id and "branch_id" not in row:
        row["branch_id"] = branch_id
    row["created_by"] = actor_id
    row["updated_by"] = actor_id
    STORE.setdefault(name, []).append(row)
    return deepcopy(row)


def update_item(name: str, item_id: str, payload: dict, organization_id: str, actor_id: str | None) -> tuple[dict | None, dict | None]:
    for row in STORE.get(name, []):
        if row.get("id") == item_id and row.get("organization_id", organization_id) == organization_id:
            before = deepcopy(row)
            row.update({key: value for key, value in payload.items() if value is not None})
            row["updated_by"] = actor_id
            return before, deepcopy(row)
    return None, None

