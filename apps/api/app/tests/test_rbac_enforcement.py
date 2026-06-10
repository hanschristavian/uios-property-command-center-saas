from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.tests.auth_helpers import AGENT_B, BRANCH_A, BRANCH_B, MANAGER_A, ORG_A, PASSWORD, AuthTestCaseMixin


class RbacEnforcementTest(AuthTestCaseMixin, unittest.TestCase):
    def test_agent_and_branch_manager_permissions(self) -> None:
        agent_client = TestClient(app)
        agent_login = agent_client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(agent_login.status_code, 200, agent_login.text)
        agent_csrf = agent_login.json()["data"]["csrf_token"]

        self.assertEqual(agent_client.get("/super-admin/organizations").status_code, 403)
        force = agent_client.post(f"/admin/users/{AGENT_B}/force-logout", headers={"X-CSRF-Token": agent_csrf}, json={"reason": "not allowed"})
        self.assertEqual(force.status_code, 403)
        self.assertEqual(force.json()["detail"]["code"], "branch_admin_required")

        manager_client = TestClient(app)
        manager_login = manager_client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(manager_login.status_code, 200, manager_login.text)
        manager_csrf = manager_login.json()["data"]["csrf_token"]
        cross_branch = manager_client.post(f"/admin/users/{AGENT_B}/force-logout", headers={"X-CSRF-Token": manager_csrf}, json={"reason": "cross branch"})
        self.assertEqual(cross_branch.status_code, 403)

        own_branch_agent = manager_client.post("/auth/dev-create-user-password", json={"organization_id": ORG_A, "branch_id": BRANCH_A, "email": "same-branch@example.test", "full_name": "Same Branch", "role_name": "AGENT", "password": "StrongPassword123!"})
        self.assertEqual(own_branch_agent.status_code, 200, own_branch_agent.text)
        user_id = own_branch_agent.json()["data"]["id"]
        same_branch = manager_client.post(f"/admin/users/{user_id}/force-logout", headers={"X-CSRF-Token": manager_csrf}, json={"reason": "same branch"})
        self.assertEqual(same_branch.status_code, 200, same_branch.text)

    def test_production_mode_rejects_dev_headers_for_branch_admin(self) -> None:
        from app.tests.auth_helpers import production_env

        with production_env():
            response = self.client.get("/branch-admin/subscription", headers={"X-Organization-Id": ORG_A, "X-Actor-Id": MANAGER_A, "X-Branch-Id": BRANCH_A})
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
