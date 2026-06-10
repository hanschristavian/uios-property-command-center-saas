from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db.models import core as models
from app.tests.auth_helpers import AGENT_A, BRANCH_A, MANAGER_A, ORG_A, PASSWORD, AuthTestCaseMixin


class ProductionAuthLoginTest(AuthTestCaseMixin, unittest.TestCase):
    def test_dev_create_user_password_hashes_and_login_events(self) -> None:
        response = self.client.post(
            "/auth/dev-create-user-password",
            json={
                "organization_id": ORG_A,
                "branch_id": BRANCH_A,
                "email": "new-agent@example.test",
                "full_name": "New Agent",
                "role_name": "AGENT",
                "password": "AnotherStrong123!",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn("password_hash", response.json()["data"])

        with self.SessionLocal() as session:
            user = session.scalars(select(models.User).where(models.User.email == "new-agent@example.test")).first()
            self.assertIsNotNone(user)
            self.assertNotEqual(user.password_hash, "AnotherStrong123!")
            self.assertTrue(user.password_hash.startswith("$argon2"))
            self.assertIsNotNone(user.password_set_at)

    def test_login_success_failure_disabled_locked_logout_and_expired_session(self) -> None:
        bad = self.client.post("/auth/login", json={"email": "manager-a@example.test", "password": "wrong", "organization_id": ORG_A})
        self.assertEqual(bad.status_code, 401)

        login = self.client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(login.status_code, 200, login.text)
        self.assertIn("csrf_token", login.json()["data"])
        set_cookie = login.headers.get("set-cookie", "")
        self.assertIn("uios_session=", set_cookie)
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=lax", set_cookie)

        session_response = self.client.get("/auth/session")
        self.assertEqual(session_response.status_code, 200, session_response.text)
        self.assertEqual(session_response.json()["data"]["user"]["id"], MANAGER_A)

        csrf = login.json()["data"]["csrf_token"]
        logout = self.client.post("/auth/logout", headers={"X-CSRF-Token": csrf})
        self.assertEqual(logout.status_code, 200, logout.text)
        self.assertEqual(self.client.get("/auth/session").status_code, 401)

        with self.SessionLocal() as session:
            events = session.scalars(
                select(models.LoginEvent).where((models.LoginEvent.email == "manager-a@example.test") | (models.LoginEvent.user_id == uuid.UUID(MANAGER_A)))
            ).all()
            event_types = {event.event_type for event in events}
            self.assertIn("LOGIN_FAILED", event_types)
            self.assertIn("LOGIN_SUCCESS", event_types)
            self.assertIn("SESSION_REVOKED", event_types)

            user = session.get(models.User, uuid.UUID(AGENT_A))
            user.auth_status = "DISABLED"
            session.commit()
        disabled = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A})
        self.assertEqual(disabled.status_code, 403)

        with self.SessionLocal() as session:
            user = session.get(models.User, uuid.UUID(AGENT_A))
            user.auth_status = "ACTIVE"
            user.locked_until = datetime.now(timezone.utc) + timedelta(hours=1)
            session.commit()
        locked = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A})
        self.assertEqual(locked.status_code, 403)

        with self.SessionLocal() as session:
            user = session.get(models.User, uuid.UUID(AGENT_A))
            user.locked_until = None
            session.commit()
        login2 = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(login2.status_code, 200, login2.text)
        with self.SessionLocal() as session:
            row = session.scalars(select(models.UserSession).where(models.UserSession.user_id == uuid.UUID(AGENT_A), models.UserSession.status == "ACTIVE")).first()
            row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            session.commit()
        self.assertEqual(self.client.get("/auth/session").status_code, 401)


if __name__ == "__main__":
    unittest.main()
