from __future__ import annotations

import unittest
import uuid

from sqlalchemy import select

from app.db.models import core as models
from app.tests.auth_helpers import AGENT_A, BRANCH_A, ORG_A, PASSWORD, AuthTestCaseMixin, production_env


class SessionCookieSecurityTest(AuthTestCaseMixin, unittest.TestCase):
    def test_cookie_flags_secure_in_non_local_and_single_session_revokes_prior(self) -> None:
        with production_env():
            first = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
            self.assertEqual(first.status_code, 200, first.text)
            self.assertIn("HttpOnly", first.headers.get("set-cookie", ""))
            self.assertIn("SameSite=lax", first.headers.get("set-cookie", ""))
            self.assertIn("Secure", first.headers.get("set-cookie", ""))

            second = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
            self.assertEqual(second.status_code, 200, second.text)

        with self.SessionLocal() as session:
            rows = session.scalars(select(models.UserSession).where(models.UserSession.user_id == uuid.UUID(AGENT_A))).all()
        self.assertEqual(len([row for row in rows if row.status == "ACTIVE"]), 1)
        self.assertEqual(len([row for row in rows if row.status == "REVOKED"]), 1)
        active = [row for row in rows if row.status == "ACTIVE"][0]
        self.assertEqual(active.auth_method, "PASSWORD")
        self.assertEqual(active.session_version, 1)
        self.assertIsNotNone(active.csrf_token_hash)
        self.assertIsNotNone(active.expires_at)

    def test_revoked_session_is_rejected(self) -> None:
        login = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(login.status_code, 200, login.text)
        csrf = login.json()["data"]["csrf_token"]
        logout = self.client.post("/auth/logout", headers={"X-CSRF-Token": csrf})
        self.assertEqual(logout.status_code, 200, logout.text)
        self.assertEqual(self.client.get("/auth/session").status_code, 401)


if __name__ == "__main__":
    unittest.main()
