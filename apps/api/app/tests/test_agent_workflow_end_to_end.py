from __future__ import annotations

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
ACTOR = "00000000-0000-0000-0000-000000000101"


class AgentWorkflowEndToEndTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="e2e@example.test", full_name="Hans Agent", role_name="AGENT", status="ACTIVE"),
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

    def headers(self) -> dict[str, str]:
        return {"X-Organization-Id": ORG_A, "X-Actor-Id": ACTOR}

    def test_hans_style_agent_workflow_without_live_send(self) -> None:
        inbound_text = "Cari rumah Mulyosari budget 1.5M KPR 3 bulan"

        lead_preview = self.client.post("/imports/leads/preview", headers=self.headers(), json={"rows": [{"raw_text": inbound_text}]}).json()["data"]
        self.assertEqual(lead_preview["summary"]["VALID"], 1)
        lead_commit = self.client.post("/imports/leads/commit", headers=self.headers(), json={"import_job_id": lead_preview["import_job"]["id"]}).json()["data"]
        lead_id = lead_commit["results"][0]["created"]["lead"]["id"]

        request_preview = self.client.post("/imports/buyer-requests/preview", headers=self.headers(), json={"text": inbound_text}).json()["data"]
        request_commit = self.client.post("/imports/buyer-requests/commit", headers=self.headers(), json={"import_job_id": request_preview["import_job"]["id"]}).json()["data"]
        buyer_request = request_commit["results"][0]["created"]
        self.assertEqual(buyer_request["preferred_area"], "Mulyosari")
        self.assertEqual(buyer_request["budget_max"], 1_500_000_000)
        self.assertEqual(buyer_request["financing"], "kpr")
        self.assertEqual(buyer_request["timeline"], "this_quarter")

        listing = self.client.post(
            "/listings",
            headers=self.headers(),
            json={"title": "Rumah Mulyosari LT 120", "area": "Mulyosari", "price": 1_450_000_000, "property_type": "house", "land_size": 120, "building_size": 90, "bedrooms": 3, "bathrooms": 2, "status": "ACTIVE"},
        ).json()["data"]
        self.assertEqual(listing["area"], "Mulyosari")

        matches = self.client.post("/matches/run", headers=self.headers(), json={"buyer_request_id": buyer_request["id"], "min_score": 40}).json()["data"]
        self.assertGreaterEqual(len(matches), 1)
        self.assertTrue(matches[0]["explanations"])

        ingest = self.client.post("/waba/webhook/dev-ingest", headers=self.headers(), json={"body": "Ada rumah Mulyosari budget 1.5M?"}).json()["data"]
        conversation_id = ingest["conversation"]["id"]
        summary = self.client.get(f"/conversations/{conversation_id}/lead-summary", headers=self.headers()).json()["data"]
        self.assertEqual(summary["area_label"], "Mulyosari")
        self.assertEqual(summary["budget_min"], 1_500_000_000)

        draft = self.client.post(f"/conversations/{conversation_id}/draft-reply", headers=self.headers(), json={}).json()["data"]
        self.assertEqual(draft["status"], "DRAFT")
        self.assertIn("Mulyosari", draft["body"])
        approval = self.client.post(f"/message-drafts/{draft['id']}/submit-for-approval", headers=self.headers()).json()["data"]["approval"]
        approved = self.client.post(f"/approvals/{approval['id']}/approve", headers=self.headers()).json()["data"]
        self.assertFalse(approved["outbound_sent"])

        actions = self.client.get("/agent/actions/today", headers=self.headers()).json()["data"]["actions"]
        lead_action = next(item for item in actions if item.get("lead_id") == lead_id)
        self.assertIn("why_am_i_seeing_this", lead_action)
        self.client.post(f"/agent/actions/{lead_action['action_id']}/done", headers=self.headers(), json={"reason": "handled in e2e"})
        after_actions = self.client.get("/agent/actions/today", headers=self.headers()).json()["data"]["actions"]
        self.assertNotIn(lead_action["action_id"], [item["action_id"] for item in after_actions])

        manager = self.client.get("/dashboard/manager", headers=self.headers()).json()["data"]
        self.assertEqual(manager["waba_needs_reply"], 0)

        with self.SessionLocal() as session:
            outbound_messages = session.scalars(select(models.Message).where(models.Message.direction == "OUTBOUND")).all()
        self.assertEqual(outbound_messages, [])


if __name__ == "__main__":
    unittest.main()
