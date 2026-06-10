from __future__ import annotations

from datetime import datetime, timedelta, timezone
import unittest
import uuid

from sqlalchemy import select

from app.db.models import core as models
from app.services.auth_service import hash_token, verify_password
from app.services.subscription_service import SubscriptionService
from app.tests.auth_helpers import BRANCH_A, MANAGER_A, ORG_A, ORG_B, PASSWORD, AuthTestCaseMixin


class UserInviteFlowTest(AuthTestCaseMixin, unittest.TestCase):
    def _create_subscription(self, *, seat_limit: int = 1) -> None:
        with self.SessionLocal() as session:
            service = SubscriptionService(session)
            service.ensure_default_plans()
            service.create_subscription(
                {
                    "organization_id": ORG_A,
                    "branch_id": BRANCH_A,
                    "plan_code": "BRANCH_5",
                    "agent_seat_limit": seat_limit,
                    "status": "ACTIVE",
                },
                platform_admin_id="test",
            )
            session.commit()

    def _manager_headers(self) -> dict[str, str]:
        _, csrf = self.login("manager-a@example.test")
        return {"X-CSRF-Token": csrf}

    def test_invite_accept_assigns_seat_and_over_limit_fails(self) -> None:
        self._create_subscription(seat_limit=1)
        headers = self._manager_headers()
        invite = self.client.post(
            "/branch-admin/users/invite",
            headers=headers,
            json={"email": "new-agent@example.test", "role_name": "AGENT"},
        )
        self.assertEqual(invite.status_code, 200, invite.text)
        token = invite.json()["data"]["dev_invite_token"]
        self.assertTrue(invite.json()["data"]["display_once_only"])

        accept = self.client.post("/auth/accept-invite", json={"token": token, "password": "InvitedAgent123!", "full_name": "New Agent"})
        self.assertEqual(accept.status_code, 200, accept.text)
        data = accept.json()["data"]
        self.assertEqual(data["user"]["email"], "new-agent@example.test")
        self.assertEqual(data["invite"]["status"], "ACCEPTED")
        self.assertEqual(data["seat_assignment"]["status"], "ACTIVE")

        over = self.client.post(
            "/branch-admin/users/invite",
            headers=headers,
            json={"email": "over-seat@example.test", "role_name": "AGENT"},
        )
        self.assertEqual(over.status_code, 400)
        self.assertEqual(over.json()["detail"]["code"], "agent_seat_limit_exceeded")

        with self.SessionLocal() as session:
            user = session.scalars(select(models.User).where(models.User.email == "new-agent@example.test")).first()
            self.assertTrue(verify_password("InvitedAgent123!", user.password_hash))
            seats = session.scalars(select(models.AgentSeatAssignment).where(models.AgentSeatAssignment.user_id == user.id, models.AgentSeatAssignment.status == "ACTIVE")).all()
            self.assertEqual(len(seats), 1)

    def test_reused_revoked_and_expired_invites_fail(self) -> None:
        self._create_subscription(seat_limit=2)
        headers = self._manager_headers()
        invite = self.client.post("/branch-admin/users/invite", headers=headers, json={"email": "reuse-agent@example.test", "role_name": "AGENT"})
        token = invite.json()["data"]["dev_invite_token"]
        self.assertEqual(self.client.post("/auth/accept-invite", json={"token": token, "password": "InviteReuse123!", "full_name": "Reuse Agent"}).status_code, 200)
        reused = self.client.post("/auth/accept-invite", json={"token": token, "password": "InviteReuse123!", "full_name": "Reuse Agent"})
        self.assertEqual(reused.status_code, 403)

        viewer_invite = self.client.post("/branch-admin/users/invite", headers=headers, json={"email": "viewer@example.test", "role_name": "VIEWER"})
        invite_id = viewer_invite.json()["data"]["invite"]["id"]
        viewer_token = viewer_invite.json()["data"]["dev_invite_token"]
        revoke = self.client.post(f"/branch-admin/invites/{invite_id}/revoke", headers=headers, json={})
        self.assertEqual(revoke.status_code, 200)
        revoked_accept = self.client.post("/auth/accept-invite", json={"token": viewer_token, "password": "ViewerPassword123!"})
        self.assertEqual(revoked_accept.status_code, 403)

        expired_invite = self.client.post("/branch-admin/users/invite", headers=headers, json={"email": "expired@example.test", "role_name": "VIEWER"})
        expired_token = expired_invite.json()["data"]["dev_invite_token"]
        with self.SessionLocal() as session:
            row = session.scalars(select(models.UserInvite).where(models.UserInvite.token_hash == hash_token(expired_token))).first()
            row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            session.commit()
        expired_accept = self.client.post("/auth/accept-invite", json={"token": expired_token, "password": "ExpiredInvite123!"})
        self.assertEqual(expired_accept.status_code, 403)
        self.assertEqual(expired_accept.json()["detail"]["code"], "invite_token_expired")

    def test_list_invites_is_branch_scoped_and_does_not_expose_hashes(self) -> None:
        self._create_subscription(seat_limit=1)
        headers = self._manager_headers()
        self.client.post("/branch-admin/users/invite", headers=headers, json={"email": "listed@example.test", "role_name": "AGENT"})
        with self.SessionLocal() as session:
            session.add(
                models.UserInvite(
                    organization_id=uuid.UUID(ORG_B),
                    email="other-org@example.test",
                    role_name="VIEWER",
                    invited_by=uuid.UUID(MANAGER_A),
                    token_hash=hash_token("other-token") or "",
                    status="PENDING",
                    expires_at=datetime.now(timezone.utc) + timedelta(days=1),
                )
            )
            session.commit()

        listed = self.client.get("/branch-admin/invites")
        self.assertEqual(listed.status_code, 200)
        rows = listed.json()["data"]
        self.assertEqual([row["email"] for row in rows], ["listed@example.test"])
        self.assertNotIn("token_hash", rows[0])
