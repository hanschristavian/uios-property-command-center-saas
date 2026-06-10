from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timedelta, timezone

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


class AgentActionWorkflowTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        due = datetime.now(timezone.utc) - timedelta(days=1)
        future = datetime.now(timezone.utc) + timedelta(days=7)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_A), organization_id=uuid.UUID(ORG_A), name="East", city="Surabaya", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="actions@example.test", full_name="Actor", role_name="AGENT", status="ACTIVE"),
                    models.Contact(id=uuid.UUID("00000000-0000-0000-0000-000000000201"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), display_name="Due Lead", normalized_phone="628111111111", source="test"),
                    models.Lead(id=uuid.UUID("00000000-0000-0000-0000-000000000301"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), contact_id=uuid.UUID("00000000-0000-0000-0000-000000000201"), status="OPEN", lifecycle_stage="WARM", score=70, next_action_at=due),
                    models.Task(id=uuid.UUID("00000000-0000-0000-0000-000000000401"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), title="Survey follow-up", task_type="SURVEY", status="OPEN", due_at=due),
                    models.Task(id=uuid.UUID("00000000-0000-0000-0000-000000000402"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), title="Future follow-up", task_type="FOLLOW_UP", status="OPEN", due_at=future),
                    models.Conversation(id=uuid.UUID("00000000-0000-0000-0000-000000000501"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), channel="WABA", status="NEEDS_REPLY", latest_message_at=due),
                    models.Message(id=uuid.UUID("00000000-0000-0000-0000-000000000601"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), conversation_id=uuid.UUID("00000000-0000-0000-0000-000000000501"), direction="INBOUND", body="Ada rumah Mulyosari budget 1.5M?", status="RECEIVED"),
                    models.Contact(id=uuid.UUID("00000000-0000-0000-0000-000000000202"), organization_id=uuid.UUID(ORG_B), display_name="Other Org", normalized_phone="628222222222", source="test"),
                    models.Lead(id=uuid.UUID("00000000-0000-0000-0000-000000000302"), organization_id=uuid.UUID(ORG_B), contact_id=uuid.UUID("00000000-0000-0000-0000-000000000202"), status="OPEN", lifecycle_stage="WARM", score=50, next_action_at=due),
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

    def headers(self, org: str = ORG_A, branch: str | None = BRANCH_A) -> dict[str, str]:
        headers = {"X-Organization-Id": org, "X-Actor-Id": ACTOR}
        if branch:
            headers["X-Branch-Id"] = branch
        return headers

    def _actions(self) -> list[dict]:
        response = self.client.get("/agent/actions/today", headers=self.headers())
        self.assertEqual(response.status_code, 200)
        return response.json()["data"]["actions"]

    def test_due_done_snooze_suppress_and_waba_actions(self) -> None:
        actions = self._actions()
        action_types = {item["action_type"] for item in actions}
        self.assertIn("followup", action_types)
        self.assertIn("survey_followup", action_types)
        self.assertIn("waba_reply", action_types)
        self.assertTrue(all(item.get("why_am_i_seeing_this") for item in actions))

        lead_action = next(item for item in actions if item["entity_type"] == "lead")
        done = self.client.post(f"/agent/actions/{lead_action['action_id']}/done", headers=self.headers(), json={"reason": "handled"})
        self.assertEqual(done.status_code, 200)
        self.assertFalse(done.json()["data"]["outbound_sent"])
        self.assertNotIn(lead_action["action_id"], [item["action_id"] for item in self._actions()])

        waba_action = next(item for item in self._actions() if item["action_type"] == "waba_reply")
        snoozed = self.client.post(f"/agent/actions/{waba_action['action_id']}/snooze", headers=self.headers(), json={"days": 7})
        self.assertEqual(snoozed.status_code, 200)
        self.assertNotIn(waba_action["action_id"], [item["action_id"] for item in self._actions()])

        survey_action = next(item for item in self._actions() if item["action_type"] == "survey_followup")
        suppressed = self.client.post(f"/agent/actions/{survey_action['action_id']}/suppress", headers=self.headers(), json={"reason": "not relevant"})
        self.assertEqual(suppressed.status_code, 200)
        self.assertNotIn(survey_action["action_id"], [item["action_id"] for item in self._actions()])

        with self.SessionLocal() as session:
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.action == "agent_action.status_changed")).all()
        self.assertEqual(len(audits), 3)

    def test_org_a_cannot_mutate_org_b_action(self) -> None:
        org_b_actions = self.client.get("/agent/actions/today", headers=self.headers(org=ORG_B, branch=None)).json()["data"]["actions"]
        response = self.client.post(f"/agent/actions/{org_b_actions[0]['action_id']}/done", headers=self.headers())
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
