from __future__ import annotations

import unittest
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import core as models
from app.dependencies import get_db
from app.main import app


PLATFORM_ADMIN = "00000000-0000-0000-0000-000000000901"
ORG_A = "00000000-0000-0000-0000-000000001001"
ORG_B = "00000000-0000-0000-0000-000000001002"
MANAGER_A = "00000000-0000-0000-0000-000000001101"
MANAGER_B = "00000000-0000-0000-0000-000000001102"
AGENTS = [f"00000000-0000-0000-0000-0000000012{index:02d}" for index in range(6)]
ORG_B_AGENT = "00000000-0000-0000-0000-000000001301"


class ControlPlaneBacktestMatrixTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add(
                models.PlatformAdmin(
                    id=uuid.UUID(PLATFORM_ADMIN),
                    email="platform-admin@kairos.test",
                    full_name="KAIROS Platform Admin",
                    role_name="SUPER_ADMIN",
                    status="ACTIVE",
                )
            )
            session.commit()

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def platform_headers(self) -> dict[str, str]:
        return {"X-Platform-Admin-Id": PLATFORM_ADMIN}

    def branch_headers(self, organization_id: str, branch_id: str, actor_id: str = MANAGER_A) -> dict[str, str]:
        return {"X-Organization-Id": organization_id, "X-Actor-Id": actor_id, "X-Branch-Id": branch_id}

    def _create_org_and_branch(self, org_id: str, branch_name: str) -> str:
        org = self.client.post(
            "/super-admin/organizations",
            headers=self.platform_headers(),
            json={"name": branch_name.replace(" Branch", " Property"), "slug": branch_name.lower().replace(" ", "-")},
        )
        self.assertEqual(org.status_code, 200, org.text)
        created_org_id = org.json()["data"]["id"]
        with self.SessionLocal() as session:
            row = session.get(models.Organization, uuid.UUID(created_org_id))
            row.id = uuid.UUID(org_id)
            session.commit()

        branch = self.client.post(
            "/super-admin/branches",
            headers=self.platform_headers(),
            json={"organization_id": org_id, "name": branch_name, "status": "ACTIVE"},
        )
        self.assertEqual(branch.status_code, 200, branch.text)
        return branch.json()["data"]["id"]

    def _seed_branch_users(self, branch_a: str, branch_b: str) -> None:
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.User(
                        id=uuid.UUID(MANAGER_A),
                        organization_id=uuid.UUID(ORG_A),
                        branch_id=uuid.UUID(branch_a),
                        email="manager-a@example.test",
                        full_name="Manager A",
                        role_name="BRANCH_MANAGER",
                        status="ACTIVE",
                    ),
                    models.User(
                        id=uuid.UUID(MANAGER_B),
                        organization_id=uuid.UUID(ORG_B),
                        branch_id=uuid.UUID(branch_b),
                        email="manager-b@example.test",
                        full_name="Manager B",
                        role_name="BRANCH_MANAGER",
                        status="ACTIVE",
                    ),
                    models.User(
                        id=uuid.UUID(ORG_B_AGENT),
                        organization_id=uuid.UUID(ORG_B),
                        branch_id=uuid.UUID(branch_b),
                        email="agent-b@example.test",
                        full_name="Agent B",
                        role_name="AGENT",
                        status="ACTIVE",
                    ),
                ]
            )
            for index, agent_id in enumerate(AGENTS):
                session.add(
                    models.User(
                        id=uuid.UUID(agent_id),
                        organization_id=uuid.UUID(ORG_A),
                        branch_id=uuid.UUID(branch_a),
                        email=f"agent{index + 1}@example.test",
                        full_name=f"Agent {index + 1}",
                        role_name="AGENT",
                        status="ACTIVE",
                    )
                )
                session.add(
                    models.AgentAvailability(
                        organization_id=uuid.UUID(ORG_A),
                        branch_id=uuid.UUID(branch_a),
                        user_id=uuid.UUID(agent_id),
                        status="AVAILABLE",
                    )
                )
            session.commit()

    def test_commercial_control_plane_backtest_matrix(self) -> None:
        branch_a = self._create_org_and_branch(ORG_A, "Surabaya Timur Branch")
        branch_b = self._create_org_and_branch(ORG_B, "Surabaya Barat Branch")
        self._seed_branch_users(branch_a, branch_b)
        headers_a = self.branch_headers(ORG_A, branch_a)
        headers_b = self.branch_headers(ORG_B, branch_b, MANAGER_B)

        # Super-admin fails closed unless a real platform-admin dev context is present.
        self.assertEqual(self.client.get("/super-admin/organizations").status_code, 403)
        self.assertEqual(self.client.get("/super-admin/organizations", headers={"X-Platform-Admin-Id": str(uuid.uuid4())}).status_code, 403)
        self.assertEqual(self.client.get("/super-admin/organizations", headers=headers_a).status_code, 403)
        self.assertEqual(self.client.get("/super-admin/organizations", headers=self.platform_headers()).status_code, 200)
        self.assertEqual(self.client.get("/super-admin/branches", headers=self.platform_headers()).status_code, 200)

        subscription = self.client.post(
            "/super-admin/subscriptions",
            headers=self.platform_headers(),
            json={"organization_id": ORG_A, "branch_id": branch_a, "plan_code": "BRANCH_5", "status": "ACTIVE"},
        )
        self.assertEqual(subscription.status_code, 200, subscription.text)
        subscription_id = subscription.json()["data"]["id"]
        self.client.post(
            "/super-admin/subscriptions",
            headers=self.platform_headers(),
            json={"organization_id": ORG_B, "branch_id": branch_b, "plan_code": "BRANCH_5", "status": "ACTIVE"},
        )

        # Branch-admin seat control enforces 5 seats, releases capacity, and blocks suspended subscriptions.
        for agent_id in AGENTS[:5]:
            response = self.client.post(f"/branch-admin/users/{agent_id}/assign-seat", headers=headers_a, json={})
            self.assertEqual(response.status_code, 200, response.text)
        sixth_blocked = self.client.post(f"/branch-admin/users/{AGENTS[5]}/assign-seat", headers=headers_a, json={})
        self.assertEqual(sixth_blocked.status_code, 400)
        self.assertEqual(sixth_blocked.json()["detail"]["code"], "agent_seat_limit_exceeded")

        released = self.client.post(f"/branch-admin/users/{AGENTS[4]}/release-seat", headers=headers_a, json={"status": "DISABLED"})
        self.assertEqual(released.status_code, 200, released.text)
        self.assertEqual(released.json()["data"]["status"], "DISABLED")
        assigned_sixth = self.client.post(f"/branch-admin/users/{AGENTS[5]}/assign-seat", headers=headers_a, json={})
        self.assertEqual(assigned_sixth.status_code, 200, assigned_sixth.text)

        suspended = self.client.patch(
            f"/super-admin/subscriptions/{subscription_id}",
            headers=self.platform_headers(),
            json={"organization_id": ORG_A, "status": "SUSPENDED"},
        )
        self.assertEqual(suspended.status_code, 200, suspended.text)
        self.client.post(f"/branch-admin/users/{AGENTS[5]}/release-seat", headers=headers_a, json={})
        blocked_on_suspended = self.client.post(f"/branch-admin/users/{AGENTS[4]}/assign-seat", headers=headers_a, json={})
        self.assertEqual(blocked_on_suspended.status_code, 400)
        self.assertEqual(blocked_on_suspended.json()["detail"]["code"], "subscription_not_active")
        reactivated = self.client.patch(
            f"/super-admin/subscriptions/{subscription_id}",
            headers=self.platform_headers(),
            json={"organization_id": ORG_A, "status": "ACTIVE"},
        )
        self.assertEqual(reactivated.status_code, 200, reactivated.text)
        self.assertEqual(self.client.post(f"/branch-admin/users/{AGENTS[4]}/assign-seat", headers=headers_a, json={}).status_code, 200)

        # Tenant scoped branch-admin APIs only show the current branch/org data.
        self.client.post(
            "/branch-admin/waba/configs",
            headers=headers_b,
            json={"display_name": "Other WABA", "phone_number_id": "phone-other", "inbound_enabled": True},
        )
        config = self.client.post(
            "/branch-admin/waba/configs",
            headers=headers_a,
            json={"display_name": "East WABA", "phone_number_id": "phone-east", "phone_display_number": "+628000", "inbound_enabled": True},
        )
        self.assertEqual(config.status_code, 200, config.text)
        self.assertFalse(config.json()["data"]["outbound_enabled"])
        configs_a = self.client.get("/branch-admin/waba/configs", headers=headers_a).json()["data"]
        self.assertEqual([row["phone_number_id"] for row in configs_a], ["phone-east"])
        subscription_a = self.client.get("/branch-admin/subscription", headers=headers_a).json()["data"]
        self.assertEqual(subscription_a["subscription"]["id"], subscription_id)
        self.assertEqual(self.client.get("/branch-admin/subscription", headers={"X-Actor-Id": MANAGER_A}).status_code, 400)
        self.assertEqual(self.client.post(f"/branch-admin/users/{AGENTS[0]}/assign-seat", headers={"X-Organization-Id": ORG_A, "X-Actor-Id": MANAGER_A}, json={}).status_code, 400)

        rule = self.client.post(
            "/branch-admin/routing/rules",
            headers=headers_a,
            json={"name": "Pilot round robin", "strategy": "ROUND_ROBIN_SEQUENTIAL", "respect_agent_availability": True},
        )
        self.assertEqual(rule.status_code, 200, rule.text)
        routing_state = self.client.get("/branch-admin/routing", headers=headers_a).json()["data"]
        self.assertEqual(len(routing_state["eligible_agents"]), 5)

        assigned = []
        for index in range(6):
            response = self.client.post(
                "/waba/webhook/dev-ingest",
                headers={"X-Actor-Id": MANAGER_A},
                json={"phone_number_id": "phone-east", "external_message_id": f"msg-{index}", "body": f"Lead {index} cari rumah Mulyosari 1.5M"},
            )
            self.assertEqual(response.status_code, 200, response.text)
            data = response.json()["data"]
            self.assertFalse(data["outbound_sent"])
            assigned.append(data["routing"]["assigned_agent_id"])
        self.assertEqual(assigned, [*AGENTS[:5], AGENTS[0]])

        with self.SessionLocal() as session:
            availability = session.scalars(select(models.AgentAvailability).where(models.AgentAvailability.user_id == uuid.UUID(AGENTS[1]))).first()
            availability.status = "AWAY"
            session.commit()
        skipped = self.client.post(
            "/waba/webhook/dev-ingest",
            headers={"X-Actor-Id": MANAGER_A},
            json={"phone_number_id": "phone-east", "external_message_id": "msg-skip-away", "body": "Lead baru Mulyosari 1.5M"},
        )
        self.assertEqual(skipped.status_code, 200, skipped.text)
        self.assertNotEqual(skipped.json()["data"]["routing"]["assigned_agent_id"], AGENTS[1])

        unknown_phone = self.client.post("/waba/webhook/dev-ingest", headers={"X-Actor-Id": MANAGER_A}, json={"phone_number_id": "unknown-phone", "body": "hello"})
        self.assertEqual(unknown_phone.status_code, 400)
        self.assertEqual(unknown_phone.json()["detail"]["code"], "waba_phone_number_unconfigured")

        performance = self.client.get("/branch-admin/performance", headers=headers_a)
        self.assertEqual(performance.status_code, 200, performance.text)
        perf = performance.json()["data"]
        self.assertGreaterEqual(perf["routing"]["assigned_total"], 7)
        self.assertIn("first_agent_action_time", perf["metric_labels"])
        self.assertIn("first_draft_time", perf["metric_labels"])
        self.assertNotIn("first_reply_sent_time", perf["metric_labels"])

        first_login = self.client.post("/auth/dev-login", json={"organization_id": ORG_A, "user_id": AGENTS[0], "branch_id": branch_a, "device_fingerprint": "device-a"})
        second_login = self.client.post("/auth/dev-login", json={"organization_id": ORG_A, "user_id": AGENTS[0], "branch_id": branch_a, "device_fingerprint": "device-b"})
        self.assertEqual(first_login.status_code, 200, first_login.text)
        self.assertEqual(second_login.status_code, 200, second_login.text)
        with self.SessionLocal() as session:
            sessions = session.scalars(select(models.UserSession).where(models.UserSession.user_id == uuid.UUID(AGENTS[0]))).all()
            login_events = session.scalars(select(models.LoginEvent).where(models.LoginEvent.user_id == uuid.UUID(AGENTS[0]))).all()
        self.assertEqual(len([row for row in sessions if row.status == "ACTIVE"]), 1)
        self.assertEqual(len([row for row in sessions if row.status == "REVOKED"]), 1)
        self.assertIn("LOGIN_SUCCESS", {row.event_type for row in login_events})
        self.assertIn("SESSION_REVOKED", {row.event_type for row in login_events})

        forced = self.client.post(f"/admin/users/{AGENTS[0]}/force-logout", headers=headers_a, json={"reason": "control-plane backtest"})
        self.assertEqual(forced.status_code, 200, forced.text)
        self.assertEqual(forced.json()["data"]["revoked_sessions"], 1)
        self.client.post("/auth/dev-login", json={"organization_id": ORG_A, "user_id": AGENTS[0], "branch_id": branch_a, "device_fingerprint": "device-c"})
        self.client.post("/auth/dev-login", json={"organization_id": ORG_B, "user_id": ORG_B_AGENT, "branch_id": branch_b, "device_fingerprint": "device-org-b"})
        sessions_a = self.client.get("/branch-admin/sessions", headers=headers_a).json()["data"]
        self.assertTrue(sessions_a)
        self.assertEqual({row["organization_id"] for row in sessions_a}, {ORG_A})
        self.assertEqual({row["branch_id"] for row in sessions_a}, {branch_a})

        missing_reason = self.client.post("/super-admin/support-access/start", headers=self.platform_headers(), json={"organization_id": ORG_A})
        self.assertEqual(missing_reason.status_code, 400)
        support = self.client.post("/super-admin/support-access/start", headers=self.platform_headers(), json={"organization_id": ORG_A, "branch_id": branch_a, "reason": "control-plane backtest"})
        self.assertEqual(support.status_code, 200, support.text)
        support_id = support.json()["data"]["id"]
        ended = self.client.post("/super-admin/support-access/end", headers=self.platform_headers(), json={"support_access_event_id": support_id})
        self.assertEqual(ended.status_code, 200, ended.text)

        branch_b_configs = self.client.get("/branch-admin/waba/configs", headers=headers_b).json()["data"]
        self.assertEqual([row["phone_number_id"] for row in branch_b_configs], ["phone-other"])
        self.assertEqual(self.client.get("/branch-admin/routing", headers=headers_b).status_code, 200)
        cross_tenant_force_logout = self.client.post(f"/admin/users/{ORG_B_AGENT}/force-logout", headers=headers_a, json={"reason": "cross tenant"})
        self.assertIn(cross_tenant_force_logout.status_code, {400, 403})

        route_paths = {route.path.lower() for route in app.routes}
        forbidden_tokens = ("/send", "/waba/send", "/waba-manual-send", "/messages/send", "/meta/send", "/auto-reply", "whatsapp-web", "whatsapp_web", "qr")
        self.assertFalse([path for path in route_paths if any(token in path for token in forbidden_tokens)])
        self.assertTrue(any(path == "/waba/webhook/dev-ingest" for path in route_paths))

        with self.SessionLocal() as session:
            assignments = session.scalars(select(models.LeadAssignmentEvent).where(models.LeadAssignmentEvent.organization_id == uuid.UUID(ORG_A))).all()
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.organization_id == uuid.UUID(ORG_A))).all()
            support_events = session.scalars(select(models.SupportAccessEvent).where(models.SupportAccessEvent.organization_id == uuid.UUID(ORG_A))).all()
            outbound_messages = session.scalars(select(models.Message).where(models.Message.direction == "OUTBOUND")).all()
            waba_config = session.scalars(select(models.WabaBranchConfig).where(models.WabaBranchConfig.phone_number_id == "phone-east")).first()

        self.assertGreaterEqual(len(assignments), 7)
        self.assertEqual(len(support_events), 1)
        self.assertEqual(support_events[0].action, "END")
        self.assertEqual(outbound_messages, [])
        self.assertFalse(waba_config.outbound_enabled)
        audit_actions = {row.action for row in audits}
        self.assertIn("subscription.created", audit_actions)
        self.assertIn("agent_seat.assigned", audit_actions)
        self.assertIn("agent_seat.disabled", audit_actions)
        self.assertIn("subscription.suspended", audit_actions)
        self.assertIn("subscription.active", audit_actions)
        self.assertIn("waba_branch_config.created", audit_actions)
        self.assertIn("lead_routing_rule.created", audit_actions)
        self.assertIn("lead_routing.assigned", audit_actions)
        self.assertIn("waba.inbound_ingested", audit_actions)
        self.assertIn("session.force_logout", audit_actions)
        self.assertIn("support_access.started", audit_actions)
        self.assertIn("support_access.ended", audit_actions)


if __name__ == "__main__":
    unittest.main()
