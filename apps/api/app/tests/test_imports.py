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


class ImportFlowTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="actor-import@example.test", full_name="Actor", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.Contact(id=uuid.UUID("00000000-0000-0000-0000-000000000501"), organization_id=uuid.UUID(ORG_A), display_name="Existing", normalized_phone="628111111111", source="seed"),
                    models.ImportJob(id=uuid.UUID("00000000-0000-0000-0000-000000000901"), organization_id=uuid.UUID(ORG_B), source_type="SUPERVISED_PASTE", import_type="listings", status="PREVIEWED"),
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
        return {"X-Organization-Id": ORG_A, "X-Actor-Id": ACTOR}

    def test_listing_import_preview_no_business_mutation_then_commit_creates_listing(self) -> None:
        preview = self.client.post(
            "/imports/listings/preview",
            headers=self.headers(),
            json={"rows": [{"title": "Pakuwon House", "area": "Pakuwon", "price": 1_400_000_000, "property_type": "house", "status": "ACTIVE"}]},
        )
        self.assertEqual(preview.status_code, 200)
        import_job_id = preview.json()["data"]["import_job"]["id"]
        with self.SessionLocal() as session:
            self.assertEqual(session.scalar(select(models.Listing).where(models.Listing.organization_id == uuid.UUID(ORG_A))), None)

        commit = self.client.post("/imports/listings/commit", headers=self.headers(), json={"import_job_id": import_job_id})
        self.assertEqual(commit.status_code, 200)
        self.assertEqual(commit.json()["data"]["summary"]["committed"], 1)
        with self.SessionLocal() as session:
            listings = session.scalars(select(models.Listing).where(models.Listing.organization_id == uuid.UUID(ORG_A))).all()
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.action.in_(["import.listings.preview", "import.listings.commit"]))).all()
        self.assertEqual(len(listings), 1)
        self.assertEqual(len(audits), 2)

    def test_buyer_request_import_commit(self) -> None:
        preview = self.client.post("/imports/buyer-requests/preview", headers=self.headers(), json={"text": "Cari rumah Mulyosari budget 1.5M KPR cepat"}).json()["data"]
        commit = self.client.post("/imports/buyer-requests/commit", headers=self.headers(), json={"import_job_id": preview["import_job"]["id"]}).json()["data"]
        self.assertEqual(commit["summary"]["committed"], 1)
        with self.SessionLocal() as session:
            requests = session.scalars(select(models.BuyerRequest).where(models.BuyerRequest.organization_id == uuid.UUID(ORG_A))).all()
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0].preferred_area, "Mulyosari")

    def test_lead_import_duplicate_phone_guard(self) -> None:
        preview = self.client.post(
            "/imports/leads/preview",
            headers=self.headers(),
            json={"rows": [{"display_name": "Duplicate", "phone": "0811-111-1111"}, {"display_name": "New Lead", "phone": "0812-222-2222"}]},
        ).json()["data"]
        statuses = [row["status"] for row in preview["rows"]]
        self.assertEqual(statuses, ["DUPLICATE", "VALID"])
        commit = self.client.post("/imports/leads/commit", headers=self.headers(), json={"import_job_id": preview["import_job"]["id"]}).json()["data"]
        self.assertEqual(commit["summary"]["committed"], 1)
        with self.SessionLocal() as session:
            leads = session.scalars(select(models.Lead).where(models.Lead.organization_id == uuid.UUID(ORG_A))).all()
        self.assertEqual(len(leads), 1)

    def test_sold_comp_import_goes_to_sold_comps_not_active_listings(self) -> None:
        preview = self.client.post("/imports/sold-comps/preview", headers=self.headers(), json={"rows": [{"area": "Mulyosari", "sold_price": 1_100_000_000, "property_type": "house"}]}).json()["data"]
        self.client.post("/imports/sold-comps/commit", headers=self.headers(), json={"import_job_id": preview["import_job"]["id"]})
        with self.SessionLocal() as session:
            comps = session.scalars(select(models.SoldComp).where(models.SoldComp.organization_id == uuid.UUID(ORG_A))).all()
            listings = session.scalars(select(models.Listing).where(models.Listing.organization_id == uuid.UUID(ORG_A))).all()
        self.assertEqual(len(comps), 1)
        self.assertEqual(len(listings), 0)

    def test_commit_requires_same_tenant_preview_evidence(self) -> None:
        response = self.client.post("/imports/listings/commit", headers=self.headers(), json={"import_job_id": "00000000-0000-0000-0000-000000000901"})
        self.assertEqual(response.status_code, 404)
        missing = self.client.post("/imports/listings/commit", headers=self.headers(), json={})
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(missing.json()["detail"]["code"], "import_evidence_required")


if __name__ == "__main__":
    unittest.main()
