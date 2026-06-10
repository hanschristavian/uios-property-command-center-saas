from __future__ import annotations

import unittest
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import core as models
from app.main import app
from app.services.auth_service import generate_totp_code
from app.tests.auth_helpers import BRANCH_A, MANAGER_A, ORG_A, PASSWORD, AuthTestCaseMixin


class MfaTotpFlowTest(AuthTestCaseMixin, unittest.TestCase):
    def _enable_mfa_for_manager(self) -> tuple[str, list[str]]:
        login = self.client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(login.status_code, 200, login.text)
        csrf = login.json()["data"]["csrf_token"]

        start = self.client.post("/auth/mfa/setup/start", headers={"X-CSRF-Token": csrf})
        self.assertEqual(start.status_code, 200, start.text)
        secret = start.json()["data"]["secret"]
        self.assertTrue(secret)
        self.assertTrue(start.json()["data"]["display_once_only"])

        confirm = self.client.post("/auth/mfa/setup/confirm", headers={"X-CSRF-Token": csrf}, json={"code": generate_totp_code(secret)})
        self.assertEqual(confirm.status_code, 200, confirm.text)
        recovery_codes = confirm.json()["data"]["recovery_codes"]
        self.assertEqual(len(recovery_codes), 10)
        self.assertTrue(confirm.json()["data"]["display_once_only"])
        return secret, recovery_codes

    def test_mfa_setup_login_challenge_and_totp_verify(self) -> None:
        secret, _ = self._enable_mfa_for_manager()

        with self.SessionLocal() as session:
            user = session.get(models.User, uuid.UUID(MANAGER_A))
            self.assertEqual(user.mfa_status, "ENABLED")
            self.assertEqual(user.mfa_totp_secret, secret)
            recovery_rows = session.scalars(select(models.AuthMfaRecoveryCode).where(models.AuthMfaRecoveryCode.user_id == uuid.UUID(MANAGER_A))).all()
            self.assertEqual(len(recovery_rows), 10)
            self.assertTrue(all(row.code_hash for row in recovery_rows))

        mfa_client = TestClient(app)
        challenge = mfa_client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(challenge.status_code, 200, challenge.text)
        data = challenge.json()["data"]
        self.assertTrue(data["mfa_required"])
        self.assertIn("mfa_challenge_token", data)
        self.assertNotIn("uios_session=", challenge.headers.get("set-cookie", ""))
        self.assertNotIn("mfa_totp_secret", data["user"])

        bad = mfa_client.post("/auth/mfa/verify-login", json={"challenge_token": data["mfa_challenge_token"], "code": "000000", "branch_id": BRANCH_A})
        self.assertEqual(bad.status_code, 403)

        verified = mfa_client.post("/auth/mfa/verify-login", json={"challenge_token": data["mfa_challenge_token"], "code": generate_totp_code(secret), "branch_id": BRANCH_A})
        self.assertEqual(verified.status_code, 200, verified.text)
        self.assertIn("uios_session=", verified.headers.get("set-cookie", ""))
        self.assertEqual(verified.json()["data"]["session"]["auth_method"], "PASSWORD_MFA")
        self.assertEqual(mfa_client.get("/auth/session").status_code, 200)

        with self.SessionLocal() as session:
            events = session.scalars(select(models.LoginEvent).where(models.LoginEvent.user_id == uuid.UUID(MANAGER_A))).all()
            event_types = {event.event_type for event in events}
            self.assertIn("MFA_SETUP_CONFIRMED", event_types)
            self.assertIn("MFA_CHALLENGE_CREATED", event_types)
            self.assertIn("MFA_LOGIN_SUCCESS", event_types)
            self.assertIn("MFA_LOGIN_FAILED", event_types)

    def test_recovery_code_is_single_use(self) -> None:
        _, recovery_codes = self._enable_mfa_for_manager()
        first_code = recovery_codes[0]

        first_client = TestClient(app)
        first_challenge = first_client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(first_challenge.status_code, 200, first_challenge.text)
        first_token = first_challenge.json()["data"]["mfa_challenge_token"]
        first_verify = first_client.post("/auth/mfa/verify-login", json={"challenge_token": first_token, "recovery_code": first_code, "branch_id": BRANCH_A})
        self.assertEqual(first_verify.status_code, 200, first_verify.text)

        second_client = TestClient(app)
        second_challenge = second_client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(second_challenge.status_code, 200, second_challenge.text)
        second_token = second_challenge.json()["data"]["mfa_challenge_token"]
        second_verify = second_client.post("/auth/mfa/verify-login", json={"challenge_token": second_token, "recovery_code": first_code, "branch_id": BRANCH_A})
        self.assertEqual(second_verify.status_code, 403)

        with self.SessionLocal() as session:
            used = session.scalars(select(models.AuthMfaRecoveryCode).where(models.AuthMfaRecoveryCode.user_id == uuid.UUID(MANAGER_A), models.AuthMfaRecoveryCode.status == "USED")).all()
            self.assertEqual(len(used), 1)

    def test_mfa_status_and_disable(self) -> None:
        secret, _ = self._enable_mfa_for_manager()
        status = self.client.get("/auth/mfa/status")
        self.assertEqual(status.status_code, 200, status.text)
        self.assertEqual(status.json()["data"]["status"], "ENABLED")
        self.assertEqual(status.json()["data"]["recovery_codes_remaining"], 10)

        csrf = self.client.get("/auth/csrf").json()["data"]["csrf_token"]
        disabled = self.client.post("/auth/mfa/disable", headers={"X-CSRF-Token": csrf}, json={"code": generate_totp_code(secret)})
        self.assertEqual(disabled.status_code, 200, disabled.text)
        self.assertEqual(disabled.json()["data"]["status"], "DISABLED")

        login = TestClient(app).post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(login.status_code, 200, login.text)
        self.assertNotIn("mfa_required", login.json()["data"])


if __name__ == "__main__":
    unittest.main()
