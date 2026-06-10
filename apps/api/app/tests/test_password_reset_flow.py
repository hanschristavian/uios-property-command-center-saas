from __future__ import annotations

from datetime import datetime, timedelta, timezone
import unittest
import uuid

from sqlalchemy import select

from app.db.models import core as models
from app.services.auth_service import hash_token, verify_password
from app.tests.auth_helpers import AGENT_A, BRANCH_A, ORG_A, PASSWORD, AuthTestCaseMixin


class PasswordResetFlowTest(AuthTestCaseMixin, unittest.TestCase):
    def test_request_reset_is_generic_and_stores_only_token_hash(self) -> None:
        response = self.client.post("/auth/request-password-reset", json={"email": "agent-a@example.test"})
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()["data"]
        self.assertTrue(data["accepted"])
        self.assertTrue(data["manual_token_available"])
        raw_token = data["dev_reset_token"]
        self.assertTrue(data["display_once_only"])

        unknown = self.client.post("/auth/request-password-reset", json={"email": "unknown@example.test"})
        self.assertEqual(unknown.status_code, 200)
        self.assertNotIn("dev_reset_token", unknown.json()["data"])

        with self.SessionLocal() as session:
            row = session.scalars(select(models.AuthPasswordResetToken).where(models.AuthPasswordResetToken.user_id == uuid.UUID(AGENT_A))).first()
            self.assertIsNotNone(row)
            self.assertNotEqual(row.token_hash, raw_token)
            self.assertEqual(row.token_hash, hash_token(raw_token))

    def test_confirm_reset_changes_password_revokes_sessions_and_token_cannot_reuse(self) -> None:
        _, csrf = self.login("agent-a@example.test")
        active_before = self.client.get("/auth/session")
        self.assertEqual(active_before.status_code, 200)

        request = self.client.post("/auth/request-password-reset", json={"email": "agent-a@example.test"})
        token = request.json()["data"]["dev_reset_token"]
        reset = self.client.post("/auth/confirm-password-reset", json={"token": token, "new_password": "NewPassword123!"})
        self.assertEqual(reset.status_code, 200, reset.text)
        self.assertGreaterEqual(reset.json()["data"]["revoked_sessions"], 1)

        revoked_session = self.client.post("/auth/logout", headers={"X-CSRF-Token": csrf})
        self.assertEqual(revoked_session.status_code, 401)

        old_login = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(old_login.status_code, 401)
        new_login = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": "NewPassword123!", "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(new_login.status_code, 200)

        reuse = self.client.post("/auth/confirm-password-reset", json={"token": token, "new_password": "AnotherPassword123!"})
        self.assertEqual(reuse.status_code, 403)
        with self.SessionLocal() as session:
            user = session.get(models.User, uuid.UUID(AGENT_A))
            self.assertTrue(verify_password("NewPassword123!", user.password_hash))
            token_row = session.scalars(select(models.AuthPasswordResetToken).where(models.AuthPasswordResetToken.token_hash == hash_token(token))).first()
            self.assertEqual(token_row.status, "USED")

    def test_expired_token_fails(self) -> None:
        request = self.client.post("/auth/request-password-reset", json={"email": "agent-a@example.test"})
        token = request.json()["data"]["dev_reset_token"]
        with self.SessionLocal() as session:
            row = session.scalars(select(models.AuthPasswordResetToken).where(models.AuthPasswordResetToken.user_id == uuid.UUID(AGENT_A))).first()
            row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            session.commit()

        response = self.client.post("/auth/confirm-password-reset", json={"token": token, "new_password": "ExpiredPassword123!"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"]["code"], "password_reset_token_expired")
