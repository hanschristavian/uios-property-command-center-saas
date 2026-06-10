#!/usr/bin/env python3
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select

from app.core.config import settings
from app.db.base import Base
from app.db.models import core as models
from app.db.session import engine, SessionLocal


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

ORG_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
ORG_B_ID = uuid.UUID("00000000-0000-0000-0000-000000000002")
BRANCH_EAST = uuid.UUID("00000000-0000-0000-0000-000000000011")
BRANCH_WEST = uuid.UUID("00000000-0000-0000-0000-000000000012")
ACTOR_ID = uuid.UUID("00000000-0000-0000-0000-000000000101")
PLATFORM_ADMIN_ID = uuid.UUID("00000000-0000-0000-0000-000000000901")
SUBSCRIPTION_PLAN_ID = uuid.UUID("00000000-0000-0000-0000-000000001401")
SUBSCRIPTION_ID = uuid.UUID("00000000-0000-0000-0000-000000001501")
WABA_CONFIG_ID = uuid.UUID("00000000-0000-0000-0000-000000001601")
ROUTING_RULE_ID = uuid.UUID("00000000-0000-0000-0000-000000001701")


def now() -> datetime:
    return datetime.now(timezone.utc)


def upsert(session, model, row: dict[str, Any]) -> Any:
    existing = session.get(model, row["id"])
    if existing:
        for key, value in row.items():
            if key != "id":
                setattr(existing, key, value)
        return existing
    instance = model(**row)
    session.add(instance)
    return instance


def seed() -> dict[str, Any]:
    if engine is None or SessionLocal is None:
        raise RuntimeError("sqlalchemy_not_installed")
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)

    session = SessionLocal()
    try:
        upsert(session, models.Organization, {"id": ORG_ID, "name": "UIOS Demo Realty", "slug": "uios-demo-realty", "status": "ACTIVE"})
        upsert(session, models.Organization, {"id": ORG_B_ID, "name": "Tenant Isolation Realty", "slug": "tenant-isolation-realty", "status": "ACTIVE"})
        session.commit()

        users = [
            (ACTOR_ID, "Ayu Manager", "ayu.manager@example.test", "BRANCH_MANAGER", BRANCH_EAST),
            (uuid.UUID("00000000-0000-0000-0000-000000000102"), "Bima Agent", "bima@example.test", "AGENT", BRANCH_EAST),
            (uuid.UUID("00000000-0000-0000-0000-000000000103"), "Citra Agent", "citra@example.test", "AGENT", BRANCH_EAST),
            (uuid.UUID("00000000-0000-0000-0000-000000000104"), "Dimas Agent", "dimas@example.test", "AGENT", BRANCH_WEST),
            (uuid.UUID("00000000-0000-0000-0000-000000000105"), "Eka Admin", "eka@example.test", "HQ_ADMIN", None),
        ]
        for user_id, name, email, role, branch_id in users:
            upsert(session, models.User, {"id": user_id, "organization_id": ORG_ID, "branch_id": branch_id, "full_name": name, "email": email, "role_name": role, "status": "ACTIVE"})
        session.commit()

        upsert(session, models.Branch, {"id": BRANCH_EAST, "organization_id": ORG_ID, "name": "Surabaya Timur", "city": "Surabaya", "status": "ACTIVE", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
        upsert(session, models.Branch, {"id": BRANCH_WEST, "organization_id": ORG_ID, "name": "Surabaya Barat", "city": "Surabaya", "status": "ACTIVE", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
        session.commit()

        upsert(session, models.PlatformAdmin, {"id": PLATFORM_ADMIN_ID, "email": "admin@kairos.example.test", "full_name": "KAIROS Super Admin", "role_name": "SUPER_ADMIN", "status": "ACTIVE"})
        upsert(
            session,
            models.SubscriptionPlan,
            {
                "id": SUBSCRIPTION_PLAN_ID,
                "code": "BRANCH_10",
                "name": "Branch 10 Agents",
                "included_agent_seats": 10,
                "max_branches": 1,
                "monthly_price_idr": 15_000_000,
                "implementation_price_idr": 75_000_000,
                "features": {"waba": "receive_only", "routing": "round_robin", "deal_radar": True},
                "status": "ACTIVE",
            },
        )
        session.commit()
        upsert(
            session,
            models.Subscription,
            {
                "id": SUBSCRIPTION_ID,
                "organization_id": ORG_ID,
                "branch_id": BRANCH_EAST,
                "plan_id": SUBSCRIPTION_PLAN_ID,
                "status": "ACTIVE",
                "agent_seat_limit": 10,
                "branch_limit": 1,
                "starts_at": now() - timedelta(days=7),
                "renews_at": now() + timedelta(days=30),
                "metadata_json": {"seed": "commercial_control_plane"},
            },
        )
        upsert(
            session,
            models.WabaBranchConfig,
            {
                "id": WABA_CONFIG_ID,
                "organization_id": ORG_ID,
                "branch_id": BRANCH_EAST,
                "display_name": "Surabaya Timur Receive-Only WABA",
                "phone_number_id": "demo-phone-surabaya-timur",
                "phone_display_number": "+62-demo",
                "status": "RECEIVE_ONLY",
                "inbound_enabled": True,
                "outbound_enabled": False,
                "metadata_json": {"send_policy": "disabled"},
            },
        )
        upsert(
            session,
            models.LeadRoutingRule,
            {
                "id": ROUTING_RULE_ID,
                "organization_id": ORG_ID,
                "branch_id": BRANCH_EAST,
                "name": "Demo round-robin",
                "strategy": "ROUND_ROBIN_SEQUENTIAL",
                "status": "ACTIVE",
                "max_open_leads_per_agent": 20,
                "respect_agent_availability": True,
                "metadata_json": {"seed": "commercial_control_plane"},
            },
        )
        session.commit()

        for user_id, _, _, role, branch_id in users:
            if role == "AGENT" and branch_id == BRANCH_EAST:
                upsert(
                    session,
                    models.AgentSeatAssignment,
                    {
                        "id": uuid.uuid5(uuid.NAMESPACE_URL, f"uios-demo-seat:{user_id}"),
                        "organization_id": ORG_ID,
                        "branch_id": BRANCH_EAST,
                        "user_id": user_id,
                        "subscription_id": SUBSCRIPTION_ID,
                        "status": "ACTIVE",
                        "created_by": ACTOR_ID,
                        "updated_by": ACTOR_ID,
                    },
                )
                upsert(
                    session,
                    models.AgentAvailability,
                    {
                        "id": uuid.uuid5(uuid.NAMESPACE_URL, f"uios-demo-availability:{user_id}"),
                        "organization_id": ORG_ID,
                        "branch_id": BRANCH_EAST,
                        "user_id": user_id,
                        "status": "AVAILABLE",
                        "max_open_leads": 20,
                        "updated_by": ACTOR_ID,
                    },
                )
        session.commit()

        contact_ids = []
        for idx in range(10):
            cid = uuid.UUID(f"00000000-0000-0000-0000-0000000002{idx:02d}")
            contact_ids.append(cid)
            upsert(session, models.Contact, {"id": cid, "organization_id": ORG_ID, "branch_id": BRANCH_EAST if idx < 6 else BRANCH_WEST, "display_name": f"Demo Contact {idx + 1}", "normalized_phone": f"+6281330000{idx:02d}", "source": "DEMO_SEED", "do_not_contact": False, "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
        session.commit()

        for idx, contact_id in enumerate(contact_ids):
            upsert(session, models.Lead, {"id": uuid.UUID(f"00000000-0000-0000-0000-0000000003{idx:02d}"), "organization_id": ORG_ID, "branch_id": BRANCH_EAST if idx < 6 else BRANCH_WEST, "contact_id": contact_id, "owner_id": users[(idx % 3) + 1][0], "lifecycle_stage": ["NEW", "QUALIFYING", "SURVEY", "NEGOTIATION"][idx % 4], "status": ["HOT", "WARM", "COLD"][idx % 3], "score": 40 + idx * 5, "next_action_at": now() + timedelta(hours=idx - 3), "notes": "Seeded pilot lead", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})

        areas = ["Mulyosari", "Wiyung", "Pakuwon", "Citraland", "Dharmahusada", "Manyar", "Kertajaya", "Klampis", "Rungkut", "Kerto Menanggal"]
        for idx in range(20):
            area = areas[idx % len(areas)]
            upsert(session, models.Listing, {"id": uuid.UUID(f"00000000-0000-0000-0000-0000000004{idx:02d}"), "organization_id": ORG_ID, "branch_id": BRANCH_EAST if idx % 2 == 0 else BRANCH_WEST, "title": f"{area} listing {idx + 1}", "area": area, "price": 850_000_000 + idx * 95_000_000, "property_type": "house" if idx % 4 else "ruko", "land_size": 90 + idx, "building_size": 75 + idx, "bedrooms": 2 + idx % 4, "bathrooms": 1 + idx % 3, "freshness_status": "FRESH", "status": "ACTIVE", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})

        for idx, area in enumerate(["Mulyosari", "Wiyung", "Pakuwon", "Citraland", "Dharmahusada"]):
            upsert(session, models.BuyerRequest, {"id": uuid.UUID(f"00000000-0000-0000-0000-0000000005{idx:02d}"), "organization_id": ORG_ID, "branch_id": BRANCH_EAST if idx < 3 else BRANCH_WEST, "contact_id": contact_ids[idx], "budget_min": 800_000_000, "budget_max": 1_800_000_000, "preferred_area": area, "property_type": "house", "timeline": "urgent" if idx == 0 else "this_quarter", "financing": "kpr" if idx % 2 == 0 else "cash", "status": "OPEN", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
        session.commit()

        for idx in range(10):
            upsert(session, models.Task, {"id": uuid.UUID(f"00000000-0000-0000-0000-0000000007{idx:02d}"), "organization_id": ORG_ID, "branch_id": BRANCH_EAST if idx < 6 else BRANCH_WEST, "title": f"{'Survey' if idx % 3 == 0 else 'Follow up'} Demo Contact {idx + 1}", "assigned_user_id": users[(idx % 3) + 1][0], "lead_id": uuid.UUID(f"00000000-0000-0000-0000-0000000003{idx:02d}"), "due_at": now() + timedelta(hours=idx - 2), "task_type": "SURVEY" if idx % 3 == 0 else "FOLLOW_UP", "status": "OPEN", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})

        for idx in range(3):
            conv_id = uuid.UUID(f"00000000-0000-0000-0000-0000000008{idx:02d}")
            upsert(session, models.Conversation, {"id": conv_id, "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "contact_id": contact_ids[idx], "channel": "WABA", "status": "NEEDS_REPLY", "latest_message_at": now() - timedelta(minutes=idx * 15), "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
        session.commit()

        for idx in range(5):
            upsert(session, models.Message, {"id": uuid.UUID(f"00000000-0000-0000-0000-0000000009{idx:02d}"), "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "conversation_id": uuid.UUID(f"00000000-0000-0000-0000-0000000008{idx % 3:02d}"), "direction": "INBOUND", "body": f"Demo inbound WABA question {idx + 1}", "status": "RECEIVED", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})

        for idx in range(3):
            draft_id = uuid.UUID(f"00000000-0000-0000-0000-0000000010{idx:02d}")
            approval_id = uuid.UUID(f"00000000-0000-0000-0000-0000000011{idx:02d}")
            upsert(session, models.MessageDraft, {"id": draft_id, "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "conversation_id": uuid.UUID(f"00000000-0000-0000-0000-0000000008{idx:02d}"), "body": "Saya cekkan opsi paling cocok dulu ya.", "status": "WAITING_APPROVAL", "approval_id": approval_id, "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
            upsert(session, models.Approval, {"id": approval_id, "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "entity_type": "message_draft", "entity_id": draft_id, "status": "WAITING_APPROVAL", "requested_by": ACTOR_ID, "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
        session.commit()

        for idx, area in enumerate(areas[:8]):
            upsert(session, models.SoldComp, {"id": uuid.UUID(f"00000000-0000-0000-0000-0000000012{idx:02d}"), "organization_id": ORG_ID, "branch_id": BRANCH_EAST if idx % 2 == 0 else BRANCH_WEST, "area": area, "sold_price": 1_050_000_000 + idx * 110_000_000, "property_type": "house", "confidence": "UNVERIFIED", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})

        import_job_id = uuid.UUID("00000000-0000-0000-0000-000000001300")
        upsert(session, models.ImportJob, {"id": import_job_id, "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "source_type": "DEMO_JSON", "import_type": "listings", "status": "PREVIEWED", "summary": {"valid": 1}, "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
        session.commit()

        import_file_id = uuid.UUID("00000000-0000-0000-0000-000000001301")
        upsert(session, models.ImportFile, {"id": import_file_id, "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "import_job_id": import_job_id, "filename": "demo-listings.json", "content_sha256": "demo", "status": "STAGED", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})
        session.commit()

        upsert(session, models.ImportRow, {"id": uuid.UUID("00000000-0000-0000-0000-000000001302"), "organization_id": ORG_ID, "branch_id": BRANCH_EAST, "import_file_id": import_file_id, "row_number": 1, "raw_payload": {"title": "Demo import row"}, "status": "VALID", "created_by": ACTOR_ID, "updated_by": ACTOR_ID})

        session.commit()
        summary = {
            "organizations": session.query(models.Organization).filter_by(id=ORG_ID).count(),
            "branches": session.query(models.Branch).filter_by(organization_id=ORG_ID).count(),
            "users": session.query(models.User).filter_by(organization_id=ORG_ID).count(),
            "contacts": session.query(models.Contact).filter_by(organization_id=ORG_ID).count(),
            "leads": session.query(models.Lead).filter_by(organization_id=ORG_ID).count(),
            "listings": session.query(models.Listing).filter_by(organization_id=ORG_ID).count(),
            "buyer_requests": session.query(models.BuyerRequest).filter_by(organization_id=ORG_ID).count(),
            "tasks": session.query(models.Task).filter_by(organization_id=ORG_ID).count(),
            "conversations": session.query(models.Conversation).filter_by(organization_id=ORG_ID).count(),
            "messages": session.query(models.Message).filter_by(organization_id=ORG_ID).count(),
            "waba_demo_messages": session.query(models.Message).filter_by(organization_id=ORG_ID, direction="INBOUND").count(),
            "approvals": session.query(models.Approval).filter_by(organization_id=ORG_ID).count(),
            "sold_comps": session.query(models.SoldComp).filter_by(organization_id=ORG_ID).count(),
            "import_jobs": session.query(models.ImportJob).filter_by(organization_id=ORG_ID).count(),
            "import_files": session.query(models.ImportFile).filter_by(organization_id=ORG_ID).count(),
            "import_rows": session.query(models.ImportRow).filter_by(organization_id=ORG_ID).count(),
            "subscription_plans": session.query(models.SubscriptionPlan).count(),
            "subscriptions": session.query(models.Subscription).filter_by(organization_id=ORG_ID).count(),
            "active_agent_seats": session.query(models.AgentSeatAssignment).filter_by(organization_id=ORG_ID, status="ACTIVE").count(),
            "platform_admins": session.query(models.PlatformAdmin).count(),
            "waba_branch_configs": session.query(models.WabaBranchConfig).filter_by(organization_id=ORG_ID).count(),
            "lead_routing_rules": session.query(models.LeadRoutingRule).filter_by(organization_id=ORG_ID).count(),
            "outbound_sent": False,
        }
        return summary
    finally:
        session.close()


def main() -> int:
    RESULTS.mkdir(exist_ok=True)
    try:
        summary = seed()
        status = "seeded"
        blocked_reason = None
    except Exception as exc:
        summary = {}
        status = "blocked"
        blocked_reason = f"{exc.__class__.__name__}: {exc}"
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "database_url_kind": "sqlite" if settings.database_url.startswith("sqlite") else "configured",
        "status": status,
        "blocked_reason": blocked_reason,
        "summary": summary,
        "outbound_sent": False,
    }
    target = RESULTS / "demo_seed_manifest.json"
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {target}")
    if blocked_reason:
        print(f"blocked: {blocked_reason}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
