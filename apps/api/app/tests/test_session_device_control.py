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
ORG_B = "00000000-0000-0000-0000-000000000002"
BRANCH_A = "00000000-0000-0000-0000-000000000011"
BRANCH_B = "00000000-0000-0000-0000-000000000021"
MANAGER = "00000000-0000-0000-0000-000000000101"
AGENT = "00000000-0000-0000-0000-000000000201"
OTHER_AGENT = "00000000-0000-0000-0000-000000000301"


class SessionDeviceControlTest(unittest.TestCase):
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
                    models.Branch(id=uuid.UUID(BRANCH_B), organization_id=uuid.UUID(ORG_A), name="West", status="ACTIVE"),
                    models.User(id=uuid.UUID(MANAGER), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="manager@example.test", full_name="Manager", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.User(id=uuid.UUID(AGENT), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="agent@example.test", full_name="Agent", role_name="AGENT", status="ACTIVE"),
                    models.User(id=uuid.UUID(OTHER_AGENT), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_B), email="other@example.test", full_name="Other", role_name="AGENT", status="ACTIVE"),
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

    def headers(self, branch: str = BRANCH_A) -> dict[str, str]:
        return {"X-Organization-Id": ORG_A, "X-Actor-Id": MANAGER, "X-Branch-Id": branch}

    def test_login_revokes_prior_session_and_force_logout(self) -> None:
        first = self.client.post("/auth/dev-login", json={"organization_id": ORG_A, "user_id": AGENT, "branch_id": BRANCH_A, "device_fingerprint": "device-a"})
        self.assertEqual(first.status_code, 200, first.text)
        self.assertIn("session", first.json())
        second = self.client.post("/auth/dev-login", json={"organization_id": ORG_A, "user_id": AGENT, "branch_id": BRANCH_A, "device_fingerprint": "device-b"})
        self.assertEqual(second.status_code, 200, second.text)

        with self.SessionLocal() as session:
            sessions = session.scalars(select(models.UserSession).where(models.UserSession.user_id == uuid.UUID(AGENT))).all()
            events = session.scalars(select(models.LoginEvent).where(models.LoginEvent.user_id == uuid.UUID(AGENT))).all()
        self.assertEqual(len([row for row in sessions if row.status == "ACTIVE"]), 1)
        self.assertEqual(len([row for row in sessions if row.status == "REVOKED"]), 1)
        self.assertIn("LOGIN_SUCCESS", {event.event_type for event in events})
        self.assertIn("SESSION_REVOKED", {event.event_type for event in events})

        response = self.client.post(f"/admin/users/{AGENT}/force-logout", headers=self.headers(), json={"reason": "demo device reset"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["data"]["revoked_sessions"], 1)
        active = self.client.get("/admin/branch/sessions", headers=self.headers()).json()["data"]
        self.assertEqual(active, [])

    def test_branch_manager_cannot_force_logout_other_branch_user(self) -> None:
        self.client.post("/auth/dev-login", json={"organization_id": ORG_A, "user_id": OTHER_AGENT, "branch_id": BRANCH_B})
        response = self.client.post(f"/admin/users/{OTHER_AGENT}/force-logout", headers=self.headers(), json={"reason": "cross branch"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"]["code"], "cross_branch_force_logout_blocked")


if __name__ == "__main__":
    unittest.main()
