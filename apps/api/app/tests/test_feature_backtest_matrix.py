from __future__ import annotations

import json
import unittest
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import core as models
from app.dependencies import get_db
from app.main import app


ORG_A = "00000000-0000-0000-0000-000000000001"
ORG_B = "00000000-0000-0000-0000-000000000002"
BRANCH_A = "00000000-0000-0000-0000-000000000011"
ACTOR = "00000000-0000-0000-0000-000000000101"


class FeatureBacktestMatrixTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_A), organization_id=uuid.UUID(ORG_A), name="East", city="Surabaya", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="feature-backtest@example.test", full_name="Hans Agent", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-00000000b001"), organization_id=uuid.UUID(ORG_B), title="Other tenant listing", area="Mulyosari", price=1_400_000_000, property_type="house", status="ACTIVE"),
                ]
            )
            session.commit()

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def headers(self, *, actor: bool = True, org: str = ORG_A) -> dict[str, str]:
        headers = {"X-Organization-Id": org, "X-Branch-Id": BRANCH_A}
        if actor:
            headers["X-Actor-Id"] = ACTOR
        return headers

    def _preview_commit(self, import_type: str, payload: dict) -> dict:
        preview = self.client.post(f"/imports/{import_type}/preview", headers=self.headers(), json=payload)
        self.assertEqual(preview.status_code, 200, preview.text)
        commit = self.client.post(
            f"/imports/{import_type}/commit",
            headers=self.headers(),
            json={"import_job_id": preview.json()["data"]["import_job"]["id"]},
        )
        self.assertEqual(commit.status_code, 200, commit.text)
        return commit.json()["data"]

    def test_full_demo_feature_backtest_matrix(self) -> None:
        self.assertEqual(self.client.get("/leads").status_code, 400)
        self.assertEqual(
            self.client.post("/listings", headers=self.headers(actor=False), json={"title": "Blocked"}).status_code,
            400,
        )

        inbound_text = "Cari rumah Mulyosari budget 1.5M KPR 3 bulan"
        lead_commit = self._preview_commit(
            "leads",
            {
                "rows": [{"raw_text": inbound_text, "source_message_key": "feature-lead-1", "source_chat": "Feature Backtest"}],
                "import_batch_id": "FEATURE-BACKTEST",
            },
        )
        lead = lead_commit["results"][0]["created"]["lead"]
        self.assertEqual(lead["raw_inbound_text"], inbound_text)
        self.assertIsNotNone(lead["next_action_at"])
        parsed_notes = json.loads(lead["notes"])
        self.assertEqual(parsed_notes["parsed_request"]["preferred_area"], "Mulyosari")
        self.assertEqual(parsed_notes["parsed_request"]["budget_min"], 1_500_000_000)
        self.assertEqual(parsed_notes["parsed_request"]["financing"], "kpr")

        before_listing_count = len(self.client.get("/listings", headers=self.headers()).json()["data"])
        listing_preview = self.client.post(
            "/imports/listings/preview",
            headers=self.headers(),
            json={
                "rows": [
                    {
                        "title": "Rumah Mulyosari backtest",
                        "area": "Mulyosari",
                        "price": 1_500_000_000,
                        "property_type": "house",
                        "land_size": 120,
                        "building_size": 90,
                        "bedrooms": 3,
                        "bathrooms": 2,
                        "status": "ACTIVE",
                        "source_message_key": "feature-listing-1",
                        "raw_post_text": "Rumah Mulyosari harga 1.5M LT 120 LB 90 KT 3 KM 2",
                    }
                ],
                "import_batch_id": "FEATURE-BACKTEST",
            },
        )
        self.assertEqual(listing_preview.status_code, 200, listing_preview.text)
        self.assertEqual(len(self.client.get("/listings", headers=self.headers()).json()["data"]), before_listing_count)
        listing_commit = self.client.post(
            "/imports/listings/commit",
            headers=self.headers(),
            json={"import_job_id": listing_preview.json()["data"]["import_job"]["id"]},
        ).json()["data"]
        listing = listing_commit["results"][0]["created"]
        self.assertEqual(listing["source_message_key"], "feature-listing-1")
        list_row = next(item for item in self.client.get("/listings", headers=self.headers()).json()["data"] if item["id"] == listing["id"])
        self.assertNotIn("raw_post_text", list_row)
        self.assertTrue(list_row["has_raw_post_text"])
        listing_detail = self.client.get(f"/listings/{listing['id']}", headers=self.headers()).json()["data"]
        self.assertIn("LT 120", listing_detail["raw_post_text"])

        buyer_commit = self._preview_commit(
            "buyer-requests",
            {
                "rows": [
                    {
                        "preferred_area": "Mulyosari",
                        "budget_min": 1_400_000_000,
                        "budget_max": 1_600_000_000,
                        "property_type": "house",
                        "timeline": "3 months",
                        "financing": "KPR",
                        "request_type": "BUYER",
                        "source_message_key": "feature-buyer-1",
                        "raw_post_text": inbound_text,
                    }
                ],
                "import_batch_id": "FEATURE-BACKTEST",
            },
        )
        buyer_request = buyer_commit["results"][0]["created"]
        self.assertEqual(buyer_request["request_type"], "BUYER")

        renter_commit = self._preview_commit(
            "buyer-requests",
            {
                "rows": [
                    {
                        "preferred_area": "Mulyosari",
                        "budget_min": 80_000_000,
                        "budget_max": 120_000_000,
                        "property_type": "house",
                        "timeline": "this_month",
                        "financing": "cash",
                        "request_type": "RENTER",
                        "source_message_key": "feature-renter-1",
                        "raw_post_text": "Butuh sewa rumah Mulyosari budget 80-120jt",
                    }
                ],
                "import_batch_id": "FEATURE-BACKTEST",
            },
        )
        renter_request = renter_commit["results"][0]["created"]

        buyer_search = self.client.get("/search/buyer-requests?area=Mulyosari&budget=1.5M", headers=self.headers()).json()["data"]["results"]
        self.assertIn(buyer_request["id"], {item["id"] for item in buyer_search})
        self.assertNotIn(renter_request["id"], {item["id"] for item in buyer_search})
        renter_search = self.client.get("/search/buyer-requests?area=Mulyosari&budget=100jt&request_type=RENTER", headers=self.headers()).json()["data"]["results"]
        self.assertIn(renter_request["id"], {item["id"] for item in renter_search})

        match_run = self.client.post("/matches/run", headers=self.headers(), json={"buyer_request_id": buyer_request["id"], "min_score": 40}).json()["data"]
        self.assertGreaterEqual(len(match_run), 1)
        self.assertGreaterEqual(match_run[0]["score"], 40)
        self.assertTrue(match_run[0]["explanations"])
        persisted_matches = self.client.get("/matches", headers=self.headers()).json()["data"]
        self.assertGreaterEqual(len(persisted_matches), 1)
        renter_match = self.client.post("/matches/run", headers=self.headers(), json={"buyer_request_id": renter_request["id"], "min_score": 50}).json()["data"]
        self.assertEqual(renter_match, [])

        sold_before = len(self.client.get("/listings", headers=self.headers()).json()["data"])
        sold_commit = self._preview_commit(
            "sold-comps",
            {
                "rows": [
                    {"area": "Mulyosari", "sold_price": 1_550_000_000, "property_type": "house", "land_size": 120, "building_size": 90, "source_message_key": "feature-sold-1", "sold_comp_fingerprint": "feature-sold-fp-1"},
                    {"area": "Mulyosari", "sold_price": 1_520_000_000, "property_type": "house", "land_size": 118, "building_size": 88, "source_message_key": "feature-sold-2", "sold_comp_fingerprint": "feature-sold-fp-2"},
                    {"area": "Mulyosari", "sold_price": 1_580_000_000, "property_type": "house", "land_size": 125, "building_size": 95, "source_message_key": "feature-sold-3", "sold_comp_fingerprint": "feature-sold-fp-3"},
                ],
                "import_batch_id": "FEATURE-BACKTEST",
            },
        )
        self.assertEqual(sold_commit["summary"]["committed"], 3)
        self.assertEqual(len(self.client.get("/listings", headers=self.headers()).json()["data"]), sold_before)
        value_check = self.client.post("/value-checks/run", headers=self.headers(), json={"listing_id": listing["id"]}).json()["data"]
        self.assertIn(value_check["result"]["verdict"], {"UNDER_MARKET_WEAK", "FAIR", "OVERPRICED", "UNDER_MARKET_STRONG"})
        radar = self.client.get("/deal-radar", headers=self.headers()).json()["data"]
        self.assertIn("not a guaranteed valuation", radar["disclaimer"])

        ingest = self.client.post("/waba/webhook/dev-ingest", headers=self.headers(), json={"body": "Ada rumah Mulyosari budget 1.5M?"}).json()["data"]
        conversation_id = ingest["conversation"]["id"]
        summary = self.client.get(f"/conversations/{conversation_id}/lead-summary", headers=self.headers()).json()["data"]
        self.assertEqual(summary["area_label"], "Mulyosari")
        self.assertEqual(summary["budget_max"], 1_500_000_000)
        draft = self.client.post(f"/conversations/{conversation_id}/draft-reply", headers=self.headers(), json={}).json()["data"]
        self.assertEqual(draft["status"], "DRAFT")
        self.assertIn("Mulyosari", draft["body"])
        submitted = self.client.post(f"/message-drafts/{draft['id']}/submit-for-approval", headers=self.headers()).json()["data"]
        approved = self.client.post(f"/approvals/{submitted['approval']['id']}/approve", headers=self.headers()).json()["data"]
        self.assertFalse(approved["outbound_sent"])

        paths = {route.path for route in app.routes}
        self.assertFalse([path for path in paths if "send" in path.lower() or "auto-reply" in path.lower()])

        actions = self.client.get("/agent/actions/today", headers=self.headers()).json()["data"]["actions"]
        lead_action = next(item for item in actions if item.get("lead_id") == lead["id"])
        self.assertIn("why_am_i_seeing_this", lead_action)
        done = self.client.post(f"/agent/actions/{lead_action['action_id']}/done", headers=self.headers(), json={"reason": "feature backtest handled"}).json()["data"]
        self.assertFalse(done["outbound_sent"])
        after_actions = self.client.get("/agent/actions/today", headers=self.headers()).json()["data"]["actions"]
        self.assertNotIn(lead_action["action_id"], {item["action_id"] for item in after_actions})

        branch = self.client.get("/analytics/branch", headers=self.headers()).json()["data"]
        hq = self.client.get("/analytics/hq", headers=self.headers()).json()["data"]
        self.assertIn("leads_by_stage", branch)
        self.assertIn("branch_comparison", hq)
        self.assertIn("areas", hq)

        org_a_listing_ids = {item["id"] for item in self.client.get("/listings", headers=self.headers()).json()["data"]}
        self.assertNotIn("00000000-0000-0000-0000-00000000b001", org_a_listing_ids)
        self.assertEqual(self.client.get("/listings/00000000-0000-0000-0000-00000000b001", headers=self.headers()).status_code, 404)

        with self.SessionLocal() as session:
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.organization_id == uuid.UUID(ORG_A))).all()
            outbound_messages = session.scalars(select(models.Message).where(models.Message.organization_id == uuid.UUID(ORG_A), models.Message.direction == "OUTBOUND")).all()
        self.assertEqual(outbound_messages, [])
        audit_actions = {audit.action for audit in audits}
        for action in {
            "import.leads.preview",
            "import.leads.commit",
            "import.listings.preview",
            "import.listings.commit",
            "import.buyer-requests.preview",
            "import.buyer-requests.commit",
            "import.sold-comps.preview",
            "import.sold-comps.commit",
            "matches.run",
            "value_check.run",
            "waba.inbound_ingested",
            "message_draft.created",
            "approval.submitted",
            "approval.approved",
            "agent_action.status_changed",
        }:
            self.assertIn(action, audit_actions)


if __name__ == "__main__":
    unittest.main()
