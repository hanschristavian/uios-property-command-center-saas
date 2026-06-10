from __future__ import annotations

from datetime import datetime, timedelta, timezone
import unittest
import uuid

from sqlalchemy import select

from app.db.models import core as models
from app.tests.auth_helpers import AGENT_A, BRANCH_A, ORG_A, PASSWORD, AuthTestCaseMixin
from scripts.session_cleanup import run_cleanup


class SessionCleanupTest(AuthTestCaseMixin, unittest.TestCase):
    def test_dry_run_and_apply_expire_sessions(self) -> None:
        login = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(login.status_code, 200)
        with self.SessionLocal() as session:
            row = session.scalars(select(models.UserSession).where(models.UserSession.user_id == uuid.UUID(AGENT_A), models.UserSession.status == "ACTIVE")).first()
            row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            session.commit()

        dry_run = run_cleanup(apply=False, session_factory=self.SessionLocal)
        self.assertEqual(dry_run["expired_sessions"], 1)
        with self.SessionLocal() as session:
            row = session.scalars(select(models.UserSession).where(models.UserSession.user_id == uuid.UUID(AGENT_A))).first()
            self.assertEqual(row.status, "ACTIVE")

        applied = run_cleanup(apply=True, session_factory=self.SessionLocal)
        self.assertEqual(applied["expired_sessions"], 1)
        with self.SessionLocal() as session:
            row = session.scalars(select(models.UserSession).where(models.UserSession.user_id == uuid.UUID(AGENT_A))).first()
            self.assertEqual(row.status, "EXPIRED")

    def test_disabled_user_sessions_are_revoked(self) -> None:
        login = self.client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(login.status_code, 200)
        with self.SessionLocal() as session:
            user = session.get(models.User, uuid.UUID(AGENT_A))
            user.auth_status = "DISABLED"
            session.commit()

        result = run_cleanup(apply=True, session_factory=self.SessionLocal)
        self.assertEqual(result["disabled_user_sessions"], 1)
        with self.SessionLocal() as session:
            row = session.scalars(select(models.UserSession).where(models.UserSession.user_id == uuid.UUID(AGENT_A))).first()
            self.assertEqual(row.status, "REVOKED")
