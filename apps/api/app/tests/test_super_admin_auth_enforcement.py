from __future__ import annotations

import unittest

from app.tests.auth_helpers import ORG_A, PASSWORD, AuthTestCaseMixin, production_env


class SuperAdminAuthEnforcementTest(AuthTestCaseMixin, unittest.TestCase):
    def test_production_requires_session_not_platform_header(self) -> None:
        with production_env():
            header_only = self.client.get("/super-admin/organizations", headers={"X-Platform-Admin-Id": "00000000-0000-0000-0000-000000000901"})
        self.assertEqual(header_only.status_code, 401)

    def test_super_admin_cookie_can_read_and_csrf_protects_mutations(self) -> None:
        response = self.client.post("/auth/login", json={"email": "super@example.test", "password": PASSWORD, "organization_id": ORG_A})
        self.assertEqual(response.status_code, 200, response.text)
        csrf = response.json()["data"]["csrf_token"]

        organizations = self.client.get("/super-admin/organizations")
        self.assertEqual(organizations.status_code, 200, organizations.text)

        missing_csrf = self.client.post("/super-admin/organizations", json={"name": "No CSRF", "slug": "no-csrf"})
        self.assertEqual(missing_csrf.status_code, 403)

        created = self.client.post("/super-admin/organizations", headers={"X-CSRF-Token": csrf}, json={"name": "With CSRF", "slug": "with-csrf"})
        self.assertEqual(created.status_code, 200, created.text)

    def test_branch_manager_cookie_cannot_call_super_admin(self) -> None:
        self.login("manager-a@example.test")
        response = self.client.get("/super-admin/organizations")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"]["code"], "platform_admin_required")


if __name__ == "__main__":
    unittest.main()
