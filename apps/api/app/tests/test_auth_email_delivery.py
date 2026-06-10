from __future__ import annotations

import os
import unittest
import uuid

from sqlalchemy import select

from app.db.models import core as models
from app.tests.auth_helpers import AGENT_A, ORG_A, AuthTestCaseMixin, production_env


class AuthEmailDeliveryTest(AuthTestCaseMixin, unittest.TestCase):
    def test_password_reset_creates_redacted_manual_email_event(self) -> None:
        response = self.client.post("/auth/request-password-reset", json={"email": "agent-a@example.test"})
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()["data"]
        raw_token = data["dev_reset_token"]
        self.assertTrue(data["manual_token_available"])
        self.assertEqual(data["email_delivery_status"], "MANUAL_COPY_READY")
        event = data["auth_email_event"]
        self.assertEqual(event["template_type"], "PASSWORD_RESET")
        self.assertEqual(event["status"], "MANUAL_COPY_READY")
        self.assertNotIn(raw_token, event["body_preview"])
        self.assertIn("<display-once-token>", event["body_preview"])

        with self.SessionLocal() as session:
            rows = session.scalars(
                select(models.AuthEmailDeliveryEvent).where(
                    models.AuthEmailDeliveryEvent.user_id == uuid.UUID(AGENT_A),
                    models.AuthEmailDeliveryEvent.template_type == "PASSWORD_RESET",
                )
            ).all()
            self.assertEqual(len(rows), 1)
            self.assertNotIn(raw_token, rows[0].body_preview or "")
            self.assertFalse(rows[0].metadata_json["raw_token_stored"])
            self.assertFalse(rows[0].metadata_json["live_email_sent"])

    def test_production_without_provider_blocks_email_and_does_not_return_token(self) -> None:
        old_mode = os.environ.get("AUTH_EMAIL_DELIVERY_MODE")
        os.environ["AUTH_EMAIL_DELIVERY_MODE"] = "manual"
        try:
            with production_env():
                response = self.client.post("/auth/request-password-reset", json={"email": "agent-a@example.test"})
        finally:
            if old_mode is None:
                os.environ.pop("AUTH_EMAIL_DELIVERY_MODE", None)
            else:
                os.environ["AUTH_EMAIL_DELIVERY_MODE"] = old_mode

        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()["data"]
        self.assertTrue(data["accepted"])
        self.assertFalse(data["manual_token_available"])
        self.assertNotIn("dev_reset_token", data)
        self.assertEqual(data["email_delivery_status"], "BLOCKED")
        self.assertEqual(data["blocked_reason"], "email_delivery_not_configured")

    def test_invite_creates_email_event_and_branch_admin_can_list_events(self) -> None:
        _, csrf = self.login("manager-a@example.test")
        response = self.client.post(
            "/branch-admin/users/invite",
            headers={"X-CSRF-Token": csrf},
            json={"email": "email-event@example.test", "role_name": "VIEWER"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()["data"]
        raw_token = data["dev_invite_token"]
        event = data["auth_email_event"]
        self.assertEqual(event["template_type"], "USER_INVITE")
        self.assertEqual(event["status"], "MANUAL_COPY_READY")
        self.assertNotIn(raw_token, event["body_preview"])

        listed = self.client.get("/branch-admin/auth-email-events")
        self.assertEqual(listed.status_code, 200, listed.text)
        rows = listed.json()["data"]
        self.assertTrue(any(row["recipient_email"] == "email-event@example.test" for row in rows))
        self.assertTrue(all(row["organization_id"] == ORG_A for row in rows))


if __name__ == "__main__":
    unittest.main()
