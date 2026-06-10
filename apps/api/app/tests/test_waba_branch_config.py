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
ORG_B = "00000000-0000-0000-0000-000000000002"
BRANCH_A = "00000000-0000-0000-0000-000000000011"
BRANCH_B = "00000000-0000-0000-0000-000000000021"
ACTOR = "00000000-0000-0000-0000-000000000101"


class WabaBranchConfigTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_A), organization_id=uuid.UUID(ORG_A), name="East", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_B), organization_id=uuid.UUID(ORG_B), name="Other", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="manager@example.test", full_name="Manager", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.WabaBranchConfig(id=uuid.UUID("00000000-0000-0000-0000-000000000901"), organization_id=uuid.UUID(ORG_B), branch_id=uuid.UUID(BRANCH_B), display_name="Other WABA", phone_number_id="other-phone", status="RECEIVE_ONLY", inbound_enabled=True, outbound_enabled=False),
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

    def headers(self) -> dict[str, str]:
        return {"X-Organization-Id": ORG_A, "X-Actor-Id": ACTOR, "X-Branch-Id": BRANCH_A}

    def test_configured_phone_maps_inbound_to_tenant_branch(self) -> None:
        config = self.client.post(
            "/branch-admin/waba/configs",
            headers=self.headers(),
            json={"display_name": "East WABA", "phone_number_id": "phone-east", "phone_display_number": "+628000", "inbound_enabled": True},
        )
        self.assertEqual(config.status_code, 200, config.text)
        self.assertFalse(config.json()["data"]["outbound_enabled"])

        response = self.client.post("/waba/webhook/dev-ingest", headers={"X-Actor-Id": ACTOR}, json={"phone_number_id": "phone-east", "body": "Ada rumah Mulyosari 1.5M?"})
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()["data"]
        self.assertEqual(data["conversation"]["organization_id"], ORG_A)
        self.assertEqual(data["conversation"]["branch_id"], BRANCH_A)
        self.assertFalse(data["outbound_sent"])

    def test_unknown_phone_fails_closed_and_cross_tenant_config_hidden(self) -> None:
        response = self.client.post("/waba/webhook/dev-ingest", headers={"X-Actor-Id": ACTOR}, json={"phone_number_id": "missing-phone", "body": "hello"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "waba_phone_number_unconfigured")
        configs = self.client.get("/branch-admin/waba/configs", headers=self.headers()).json()["data"]
        self.assertEqual(configs, [])
        with self.SessionLocal() as session:
            outbound = session.scalars(select(models.Message).where(models.Message.direction == "OUTBOUND")).all()
        self.assertEqual(outbound, [])


if __name__ == "__main__":
    unittest.main()
