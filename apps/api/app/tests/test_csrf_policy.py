from __future__ import annotations

import unittest

from app.tests.auth_helpers import AuthTestCaseMixin


class CsrfPolicyTest(AuthTestCaseMixin, unittest.TestCase):
    def test_cookie_unsafe_requires_csrf_and_safe_get_does_not(self) -> None:
        _, csrf = self.login("manager-a@example.test")

        safe = self.client.get("/branch-admin/subscription")
        self.assertEqual(safe.status_code, 200, safe.text)

        missing = self.client.post("/branch-admin/waba/configs", json={"display_name": "East WABA", "phone_number_id": "csrf-phone"})
        self.assertEqual(missing.status_code, 403)
        self.assertEqual(missing.json()["detail"]["code"], "csrf_token_invalid")

        ok = self.client.post(
            "/branch-admin/waba/configs",
            headers={"X-CSRF-Token": csrf},
            json={"display_name": "East WABA", "phone_number_id": "csrf-phone", "inbound_enabled": True},
        )
        self.assertEqual(ok.status_code, 200, ok.text)
        self.assertFalse(ok.json()["data"]["outbound_enabled"])

    def test_auth_csrf_can_rotate_token(self) -> None:
        _, csrf = self.login("manager-a@example.test")
        rotated = self.client.get("/auth/csrf")
        self.assertEqual(rotated.status_code, 200, rotated.text)
        new_csrf = rotated.json()["data"]["csrf_token"]
        self.assertNotEqual(new_csrf, csrf)
        self.assertEqual(self.client.post("/auth/logout", headers={"X-CSRF-Token": new_csrf}).status_code, 200)


if __name__ == "__main__":
    unittest.main()
