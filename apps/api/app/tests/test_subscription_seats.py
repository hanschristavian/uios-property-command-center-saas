from __future__ import annotations

import unittest
import uuid

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import core as models
from app.services.subscription_service import SubscriptionService


ORG_A = "00000000-0000-0000-0000-000000000001"
ORG_B = "00000000-0000-0000-0000-000000000002"
BRANCH_A = "00000000-0000-0000-0000-000000000011"
BRANCH_B = "00000000-0000-0000-0000-000000000021"
ACTOR = "00000000-0000-0000-0000-000000000101"


class SubscriptionSeatsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_A), organization_id=uuid.UUID(ORG_A), name="East", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_B), organization_id=uuid.UUID(ORG_B), name="West", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="manager@example.test", full_name="Manager", role_name="BRANCH_MANAGER", status="ACTIVE"),
                ]
            )
            for index in range(6):
                session.add(
                    models.User(
                        id=uuid.UUID(f"00000000-0000-0000-0000-0000000002{index:02d}"),
                        organization_id=uuid.UUID(ORG_A),
                        branch_id=uuid.UUID(BRANCH_A),
                        email=f"agent{index}@example.test",
                        full_name=f"Agent {index}",
                        role_name="AGENT",
                        status="ACTIVE",
                    )
                )
            session.commit()

    def tearDown(self) -> None:
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def test_seat_limit_release_suspend_and_tenant_scope(self) -> None:
        with self.SessionLocal() as session:
            service = SubscriptionService(session)
            service.ensure_default_plans()
            subscription = service.create_subscription({"organization_id": ORG_A, "branch_id": BRANCH_A, "plan_code": "BRANCH_5", "status": "ACTIVE"})
            for index in range(5):
                service.assign_agent_seat(ORG_A, BRANCH_A, f"00000000-0000-0000-0000-0000000002{index:02d}", actor_id=ACTOR)
            self.assertEqual(service.count_active_agent_seats(ORG_A, BRANCH_A, subscription_id=subscription["id"]), 5)
            with self.assertRaisesRegex(ValueError, "agent_seat_limit_exceeded"):
                service.assign_agent_seat(ORG_A, BRANCH_A, "00000000-0000-0000-0000-000000000205", actor_id=ACTOR)

            released = service.release_agent_seat(ORG_A, BRANCH_A, "00000000-0000-0000-0000-000000000200", actor_id=ACTOR)
            self.assertEqual(released["status"], "RELEASED")
            service.assign_agent_seat(ORG_A, BRANCH_A, "00000000-0000-0000-0000-000000000205", actor_id=ACTOR)
            self.assertEqual(service.count_active_agent_seats(ORG_A, BRANCH_A, subscription_id=subscription["id"]), 5)

            service.suspend_subscription(ORG_A, subscription["id"], actor_id=ACTOR)
            service.release_agent_seat(ORG_A, BRANCH_A, "00000000-0000-0000-0000-000000000201", actor_id=ACTOR)
            with self.assertRaisesRegex(ValueError, "subscription_not_active"):
                service.assign_agent_seat(ORG_A, BRANCH_A, "00000000-0000-0000-0000-000000000201", actor_id=ACTOR)

            self.assertIsNone(service.active_subscription_for_branch(ORG_B, BRANCH_B))
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.organization_id == uuid.UUID(ORG_A))).all()
            audit_actions = {audit.action for audit in audits}
            self.assertIn("subscription.created", audit_actions)
            self.assertIn("agent_seat.assigned", audit_actions)
            self.assertIn("agent_seat.released", audit_actions)
            self.assertIn("subscription.suspended", audit_actions)


if __name__ == "__main__":
    unittest.main()
