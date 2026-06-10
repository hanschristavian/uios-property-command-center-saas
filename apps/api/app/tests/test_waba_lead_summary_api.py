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


class WabaLeadSummaryApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="waba-summary@example.test", full_name="Actor", role_name="AGENT", status="ACTIVE"),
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

    def test_lead_summary_and_deterministic_draft_are_receive_only(self) -> None:
        ingest = self.client.post("/waba/webhook/dev-ingest", headers=self.headers(), json={"body": "Ada rumah Mulyosari budget 1.5M? KPR bisa?"})
        self.assertEqual(ingest.status_code, 200)
        conversation_id = ingest.json()["data"]["conversation"]["id"]

        summary = self.client.get(f"/conversations/{conversation_id}/lead-summary", headers=self.headers()).json()["data"]
        self.assertEqual(summary["area_label"], "Mulyosari")
        self.assertEqual(summary["budget_min"], 1_500_000_000)
        self.assertEqual(summary["financing_label"], "KPR")
        self.assertFalse(summary["outbound_sent"])
        self.assertFalse(summary["llm_called"])

        draft = self.client.post(f"/conversations/{conversation_id}/draft-reply", headers=self.headers(), json={}).json()["data"]
        self.assertEqual(draft["status"], "DRAFT")
        self.assertIn("Mulyosari", draft["body"])
        self.assertFalse(draft["outbound_sent"])

        submitted = self.client.post(f"/message-drafts/{draft['id']}/submit-for-approval", headers=self.headers()).json()["data"]
        approved = self.client.post(f"/approvals/{submitted['approval']['id']}/approve", headers=self.headers()).json()["data"]
        self.assertFalse(approved["outbound_sent"])

        with self.SessionLocal() as session:
            outbound_messages = session.scalars(select(models.Message).where(models.Message.direction == "OUTBOUND")).all()
        self.assertEqual(outbound_messages, [])


if __name__ == "__main__":
    unittest.main()
