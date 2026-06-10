from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import core as models
from app.dependencies import get_db
from app.main import app


ORG_A = "00000000-0000-0000-0000-000000000001"
BRANCH_A = "00000000-0000-0000-0000-000000000011"
ACTOR = "00000000-0000-0000-0000-000000000101"
AGENT = "00000000-0000-0000-0000-000000000201"


class AgentPerformanceMetricsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        now = datetime.now(timezone.utc)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_A), organization_id=uuid.UUID(ORG_A), name="East", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="manager@example.test", full_name="Manager", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.User(id=uuid.UUID(AGENT), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="agent@example.test", full_name="Agent", role_name="AGENT", status="ACTIVE"),
                    models.Lead(id=uuid.UUID("00000000-0000-0000-0000-000000000301"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), owner_id=uuid.UUID(AGENT), status="OPEN", lifecycle_stage="NEW", score=20),
                    models.Conversation(id=uuid.UUID("00000000-0000-0000-0000-000000000401"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), channel="WABA", status="NEEDS_REPLY", latest_message_at=now),
                    models.Message(id=uuid.UUID("00000000-0000-0000-0000-000000000501"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), conversation_id=uuid.UUID("00000000-0000-0000-0000-000000000401"), direction="INBOUND", body="Ada rumah?", status="RECEIVED", created_at=now - timedelta(minutes=5)),
                    models.LeadAssignmentEvent(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), lead_id=uuid.UUID("00000000-0000-0000-0000-000000000301"), conversation_id=uuid.UUID("00000000-0000-0000-0000-000000000401"), assigned_agent_id=uuid.UUID(AGENT), assignment_reason="test", assignment_sequence_number=1, status="ASSIGNED", created_at=now),
                    models.Task(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), title="Overdue follow-up", task_type="FOLLOW_UP", status="OPEN", assigned_user_id=uuid.UUID(AGENT), due_at=now - timedelta(days=1)),
                    models.AuditLog(organization_id=uuid.UUID(ORG_A), actor_id=uuid.UUID(ACTOR), action="agent_action.status_changed", entity_type="agent_action", after={"action_state": {"outcome": "done", "branch_id": BRANCH_A}}),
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
        return {"X-Organization-Id": ORG_A, "X-Actor-Id": ACTOR, "X-Branch-Id": BRANCH_A}

    def test_branch_agent_and_routing_metrics(self) -> None:
        branch = self.client.get("/branch-admin/performance", headers=self.headers())
        self.assertEqual(branch.status_code, 200, branch.text)
        data = branch.json()["data"]
        self.assertEqual(data["agents"][0]["leads_assigned"], 1)
        self.assertEqual(data["agents"][0]["open_leads"], 1)
        self.assertEqual(data["routing"]["assigned_total"], 1)
        self.assertEqual(data["action_metrics"]["done"], 1)
        self.assertEqual(data["sla_buckets"]["overdue"], 1)
        self.assertIn("first_agent_action_time", data["metric_labels"])

        agent_perf = self.client.get("/analytics/agent-performance", headers=self.headers()).json()["data"]
        routing = self.client.get("/analytics/routing", headers=self.headers()).json()["data"]
        self.assertEqual(agent_perf["agents"][0]["agent"], "Agent")
        self.assertEqual(routing["assignments_by_status"]["ASSIGNED"], 1)


if __name__ == "__main__":
    unittest.main()
