from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.tests.auth_helpers import BRANCH_A, BRANCH_B, ORG_A, PASSWORD, AuthTestCaseMixin


class BranchAdminAuthEnforcementTest(AuthTestCaseMixin, unittest.TestCase):
    def test_branch_manager_can_read_own_branch_and_agent_cannot(self) -> None:
        manager_client = TestClient(app)
        manager_login = manager_client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(manager_login.status_code, 200, manager_login.text)
        subscription = manager_client.get("/branch-admin/subscription")
        self.assertEqual(subscription.status_code, 200, subscription.text)

        agent_client = TestClient(app)
        agent_login = agent_client.post("/auth/login", json={"email": "agent-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_A})
        self.assertEqual(agent_login.status_code, 200, agent_login.text)
        self.assertEqual(agent_client.get("/branch-admin/subscription").status_code, 403)

    def test_branch_manager_cannot_manage_other_branch(self) -> None:
        manager_client = TestClient(app)
        login = manager_client.post("/auth/login", json={"email": "manager-a@example.test", "password": PASSWORD, "organization_id": ORG_A, "branch_id": BRANCH_B})
        self.assertEqual(login.status_code, 200, login.text)
        response = manager_client.get("/branch-admin/sessions")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"]["code"], "cross_branch_admin_blocked")


if __name__ == "__main__":
    unittest.main()
