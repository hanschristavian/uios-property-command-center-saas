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
ACTOR = "00000000-0000-0000-0000-000000000101"


class DbBackendTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="actor@example.test", full_name="Actor", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.Lead(id=uuid.UUID("00000000-0000-0000-0000-000000000301"), organization_id=uuid.UUID(ORG_B), lifecycle_stage="NEW", status="HOT", score=1),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000401"), organization_id=uuid.UUID(ORG_B), title="Org B Listing", area="Wiyung", price=1_000_000_000, property_type="house", status="ACTIVE"),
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

    def headers(self, org: str = ORG_A, actor: str = ACTOR) -> dict[str, str]:
        return {"X-Organization-Id": org, "X-Actor-Id": actor}

    def test_missing_tenant_fails_closed(self) -> None:
        response = self.client.get("/leads")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "tenant_context_required")

    def test_missing_actor_on_write_fails_closed(self) -> None:
        response = self.client.post("/leads", headers={"X-Organization-Id": ORG_A}, json={"status": "HOT"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "actor_context_required")

    def test_org_a_cannot_read_org_b_leads(self) -> None:
        response = self.client.get("/leads", headers=self.headers())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"], [])

    def test_org_a_cannot_read_org_b_listings(self) -> None:
        response = self.client.get("/listings", headers=self.headers())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"], [])

    def test_lead_crud_persists_across_session_and_audits(self) -> None:
        created = self.client.post("/leads", headers=self.headers(), json={"lifecycle_stage": "NEW", "status": "WARM", "score": 42}).json()["data"]
        lead_id = created["id"]
        response = self.client.patch(f"/leads/{lead_id}", headers=self.headers(), json={"status": "HOT"})
        self.assertEqual(response.status_code, 200)
        with self.SessionLocal() as session:
            lead = session.get(models.Lead, uuid.UUID(lead_id))
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.organization_id == uuid.UUID(ORG_A))).all()
        self.assertEqual(lead.status, "HOT")
        self.assertGreaterEqual(len(audits), 2)

    def test_listing_crud_persists_across_session_and_audits(self) -> None:
        created = self.client.post(
            "/listings",
            headers=self.headers(),
            json={"title": "Mulyosari House", "area": "Mulyosari", "price": 1_300_000_000, "property_type": "house", "status": "ACTIVE"},
        ).json()["data"]
        response = self.client.patch(f"/listings/{created['id']}", headers=self.headers(), json={"price": 1_250_000_000})
        self.assertEqual(response.status_code, 200)
        with self.SessionLocal() as session:
            listing = session.get(models.Listing, uuid.UUID(created["id"]))
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.entity_type == "listing")).all()
        self.assertEqual(listing.price, 1_250_000_000)
        self.assertGreaterEqual(len(audits), 2)

    def test_match_run_persists_match_explanations_and_audit(self) -> None:
        buyer_request = self.client.post(
            "/buyer-requests",
            headers=self.headers(),
            json={"preferred_area": "Mulyosari", "budget_min": 1_000_000_000, "budget_max": 1_500_000_000, "property_type": "house", "status": "ACTIVE"},
        ).json()["data"]
        self.client.post(
            "/listings",
            headers=self.headers(),
            json={"title": "Rumah Mulyosari", "area": "Mulyosari", "price": 1_250_000_000, "property_type": "house", "bedrooms": 3, "bathrooms": 2, "status": "ACTIVE"},
        )

        response = self.client.post("/matches/run", headers=self.headers(), json={"buyer_request_id": buyer_request["id"], "min_score": 50})
        self.assertEqual(response.status_code, 200)
        matches = response.json()["data"]
        self.assertEqual(len(matches), 1)
        self.assertFalse(matches[0]["blocked_reasons"])
        self.assertIn("budget_overlap", matches[0]["explanations"])

        with self.SessionLocal() as session:
            persisted_matches = session.scalars(select(models.Match).where(models.Match.organization_id == uuid.UUID(ORG_A))).all()
            explanations = session.scalars(select(models.MatchExplanation).where(models.MatchExplanation.organization_id == uuid.UUID(ORG_A))).all()
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.action == "matches.run")).all()
        self.assertEqual(len(persisted_matches), 1)
        self.assertGreaterEqual(len(explanations), 1)
        self.assertEqual(len(audits), 1)


if __name__ == "__main__":
    unittest.main()
