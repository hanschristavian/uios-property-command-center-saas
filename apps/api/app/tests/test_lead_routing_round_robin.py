from __future__ import annotations

import unittest
import uuid

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import core as models
from app.services.lead_routing_service import LeadRoutingService
from app.services.subscription_service import SubscriptionService


ORG_A = "00000000-0000-0000-0000-000000000001"
BRANCH_A = "00000000-0000-0000-0000-000000000011"
ACTOR = "00000000-0000-0000-0000-000000000101"


class LeadRoutingRoundRobinTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_A), organization_id=uuid.UUID(ORG_A), name="East", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="manager@example.test", full_name="Manager", role_name="BRANCH_MANAGER", status="ACTIVE"),
                ]
            )
            for index in range(6):
                user_id = uuid.UUID(f"00000000-0000-0000-0000-0000000002{index:02d}")
                session.add(models.User(id=user_id, organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email=f"agent{index}@example.test", full_name=f"Agent {index}", role_name="AGENT", status="ACTIVE"))
                session.add(models.AgentAvailability(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), user_id=user_id, status="AVAILABLE"))
            session.commit()
            service = SubscriptionService(session)
            service.ensure_default_plans()
            service.create_subscription({"organization_id": ORG_A, "branch_id": BRANCH_A, "plan_code": "BRANCH_10", "status": "ACTIVE"})
            for index in range(5):
                service.assign_agent_seat(ORG_A, BRANCH_A, f"00000000-0000-0000-0000-0000000002{index:02d}", actor_id=ACTOR)
            LeadRoutingService(session).create_rule(ORG_A, BRANCH_A, {"name": "Round robin", "respect_agent_availability": True}, actor_id=ACTOR)
            session.commit()

    def tearDown(self) -> None:
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def _create_lead(self, session, index: int) -> str:
        row = models.Lead(id=uuid.UUID(f"00000000-0000-0000-0000-000000001{index:03d}"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), status="OPEN", lifecycle_stage="NEW", score=10)
        session.add(row)
        session.flush()
        return str(row.id)

    def test_round_robin_sequential_skips_disabled_unseated_and_unavailable_agents(self) -> None:
        with self.SessionLocal() as session:
            routing = LeadRoutingService(session)
            assigned = []
            for index in range(6):
                event = routing.assign_next(ORG_A, BRANCH_A, actor_id=ACTOR, lead_id=self._create_lead(session, index))
                assigned.append(event["assigned_agent_id"])
            self.assertEqual(
                assigned,
                [
                    "00000000-0000-0000-0000-000000000200",
                    "00000000-0000-0000-0000-000000000201",
                    "00000000-0000-0000-0000-000000000202",
                    "00000000-0000-0000-0000-000000000203",
                    "00000000-0000-0000-0000-000000000204",
                    "00000000-0000-0000-0000-000000000200",
                ],
            )
            self.assertNotIn("00000000-0000-0000-0000-000000000205", {agent["id"] for agent in routing.eligible_agents(ORG_A, BRANCH_A)})

            SubscriptionService(session).release_agent_seat(ORG_A, BRANCH_A, "00000000-0000-0000-0000-000000000201", actor_id=ACTOR, status="DISABLED")
            availability = session.scalars(select(models.AgentAvailability).where(models.AgentAvailability.user_id == uuid.UUID("00000000-0000-0000-0000-000000000202"))).first()
            availability.status = "AWAY"
            eligible_ids = {agent["id"] for agent in routing.eligible_agents(ORG_A, BRANCH_A)}
            self.assertNotIn("00000000-0000-0000-0000-000000000201", eligible_ids)
            self.assertNotIn("00000000-0000-0000-0000-000000000202", eligible_ids)

            for user_id in list(eligible_ids):
                SubscriptionService(session).release_agent_seat(ORG_A, BRANCH_A, user_id, actor_id=ACTOR)
            event = routing.assign_next(ORG_A, BRANCH_A, actor_id=ACTOR, lead_id=self._create_lead(session, 50))
            self.assertEqual(event["status"], "UNASSIGNED_NO_ELIGIBLE_AGENT")
            self.assertEqual(event["blocked_reason"], "no_eligible_agent")

            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.action.in_(["lead_routing.assigned", "lead_routing.unassigned"]))).all()
            self.assertGreaterEqual(len(audits), 7)


if __name__ == "__main__":
    unittest.main()
