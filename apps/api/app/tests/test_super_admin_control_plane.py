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


ORG_A = "00000000-0000-0000-0000-000000000001"
ADMIN = "00000000-0000-0000-0000-000000000901"
ACTOR = "00000000-0000-0000-0000-000000000101"


class SuperAdminControlPlaneTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="manager@example.test", full_name="Manager", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.PlatformAdmin(id=uuid.UUID(ADMIN), email="admin@kairos.test", full_name="KAIROS Admin", role_name="SUPER_ADMIN", status="ACTIVE"),
                ]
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
        return {"X-Platform-Admin-Id": ADMIN}

    def test_missing_platform_admin_fails_closed_and_user_header_is_not_enough(self) -> None:
        self.assertEqual(self.client.get("/super-admin/organizations").status_code, 403)
        response = self.client.get("/super-admin/organizations", headers={"X-Actor-Id": ACTOR, "X-Organization-Id": ORG_A})
        self.assertEqual(response.status_code, 403)

    def test_super_admin_can_list_orgs_and_usage(self) -> None:
        response = self.client.get("/super-admin/organizations", headers=self.platform_headers())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"][0]["id"], ORG_A)
        usage = self.client.get("/super-admin/usage", headers=self.platform_headers())
        self.assertEqual(usage.status_code, 200)
        self.assertGreaterEqual(usage.json()["data"]["organizations"], 1)

    def test_support_access_requires_reason_and_writes_event(self) -> None:
        blocked = self.client.post("/super-admin/support-access/start", headers=self.platform_headers(), json={"organization_id": ORG_A})
        self.assertEqual(blocked.status_code, 400)
        response = self.client.post("/super-admin/support-access/start", headers=self.platform_headers(), json={"organization_id": ORG_A, "reason": "debug pilot import"})
        self.assertEqual(response.status_code, 200, response.text)
        event_id = response.json()["data"]["id"]
        ended = self.client.post("/super-admin/support-access/end", headers=self.platform_headers(), json={"support_access_event_id": event_id})
        self.assertEqual(ended.status_code, 200)
        with self.SessionLocal() as session:
            events = session.scalars(select(models.SupportAccessEvent)).all()
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.action.in_(["support_access.started", "support_access.ended"]))).all()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].action, "END")
        self.assertEqual(len(audits), 2)


if __name__ == "__main__":
    unittest.main()
