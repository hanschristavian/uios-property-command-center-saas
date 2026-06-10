from __future__ import annotations

import unittest
import uuid

from sqlalchemy import select

from app.db.models import core as models
from app.tests.auth_helpers import AGENT_A, BRANCH_A, MANAGER_A, ORG_A, PASSWORD, AuthTestCaseMixin


class AuthRateLimitingTest(AuthTestCaseMixin, unittest.TestCase):
    def test_repeated_failed_login_blocks_later_attempt_and_logs_event(self) -> None:
        for _ in range(5):
            response = self.client.post("/auth/login", json={"email": "manager-a@example.test", "password": "wrong-password", "organization_id": ORG_A, "branch_id": BRANCH_A})
            self.assertEqual(response.status_code, 401)

        blocked = self.client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.json()["detail"]["code"], "login_rate_limited")

        with self.SessionLocal() as session:
            rate_events = session.scalars(select(models.AuthRateLimitEvent).where(models.AuthRateLimitEvent.email == "manager-a@example.test")).all()
            self.assertGreaterEqual(len(rate_events), 6)
            login_events = session.scalars(select(models.LoginEvent).where(models.LoginEvent.reason == "login_rate_limited")).all()
            self.assertEqual(len(login_events), 1)

    def test_successful_login_resets_failed_counter_without_incrementing_rate_count(self) -> None:
        bad = self.client.post("/auth/login", json={"email": "manager-a@example.test", "password": "wrong-password", "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(bad.status_code, 401)
        good = self.client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(good.status_code, 200, good.text)
        with self.SessionLocal() as session:
            user = session.get(models.User, uuid.UUID(MANAGER_A))
            self.assertEqual(user.failed_login_count, 0)
            attempts = session.scalars(select(models.AuthRateLimitEvent).where(models.AuthRateLimitEvent.event_type == "LOGIN_ATTEMPT")).all()
            self.assertEqual(len(attempts), 1)

    def test_reset_request_limit_blocks_abuse_without_tenant_leak(self) -> None:
        for _ in range(3):
            response = self.client.post("/auth/request-password-reset", json={"email": "agent-a@example.test"})
            self.assertEqual(response.status_code, 200)
            self.assertIn("dev_reset_token", response.json()["data"])

        blocked = self.client.post("/auth/request-password-reset", json={"email": "agent-a@example.test"})
        self.assertEqual(blocked.status_code, 200)
        data = blocked.json()["data"]
        self.assertTrue(data["accepted"])
        self.assertFalse(data["manual_token_available"])
        self.assertNotIn("dev_reset_token", data)

        with self.SessionLocal() as session:
            blocked_events = session.scalars(select(models.AuthRateLimitEvent).where(models.AuthRateLimitEvent.event_type == "PASSWORD_RESET_BLOCKED")).all()
            self.assertEqual(len(blocked_events), 1)
            token_rows = session.scalars(select(models.AuthPasswordResetToken).where(models.AuthPasswordResetToken.user_id == uuid.UUID(AGENT_A))).all()
            self.assertEqual(len(token_rows), 3)
