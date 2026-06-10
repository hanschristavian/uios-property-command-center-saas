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
ACTOR = "00000000-0000-0000-0000-000000000101"


class ImportAgentWorkflowTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="import-agent@example.test", full_name="Actor", role_name="AGENT", status="ACTIVE"),
                    models.Contact(id=uuid.UUID("00000000-0000-0000-0000-000000000201"), organization_id=uuid.UUID(ORG_A), display_name="Existing", normalized_phone="628111111111", source="seed"),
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

    def test_supervised_text_preview_commit_and_separation(self) -> None:
        listing_preview = self.client.post("/imports/listings/preview", headers=self.headers(), json={"text": "Rumah Mulyosari harga 1.5M LT 120 LB 90 KT 3 KM 2"}).json()["data"]
        self.assertEqual(listing_preview["summary"]["VALID"], 1)
        listing_commit = self.client.post("/imports/listings/commit", headers=self.headers(), json={"import_job_id": listing_preview["import_job"]["id"]}).json()["data"]
        self.assertEqual(listing_commit["summary"]["committed"], 1)

        sold_preview = self.client.post("/imports/sold-comps/preview", headers=self.headers(), json={"text": "Rumah Mulyosari SOLD harga 1.2M LT 120"}).json()["data"]
        self.assertEqual(sold_preview["summary"]["VALID"], 1)
        self.client.post("/imports/sold-comps/commit", headers=self.headers(), json={"import_job_id": sold_preview["import_job"]["id"]})

        lead_preview = self.client.post(
            "/imports/leads/preview",
            headers=self.headers(),
            json={"rows": [{"display_name": "Duplicate", "phone": "0811-111-1111"}, {"raw_text": "Cari rumah Mulyosari budget 1.5M KPR 3 bulan"}]},
        ).json()["data"]
        self.assertEqual([row["status"] for row in lead_preview["rows"]], ["DUPLICATE", "VALID"])
        self.client.post("/imports/leads/commit", headers=self.headers(), json={"import_job_id": lead_preview["import_job"]["id"]})

        ambiguous = self.client.post("/imports/listings/preview", headers=self.headers(), json={"rows": ["1. Rumah Mulyosari 1.5M\n2. Rumah Wiyung 2M"]}).json()["data"]
        self.assertEqual(ambiguous["summary"]["REJECTED"], 1)

        with self.SessionLocal() as session:
            listings = session.scalars(select(models.Listing).where(models.Listing.organization_id == uuid.UUID(ORG_A))).all()
            comps = session.scalars(select(models.SoldComp).where(models.SoldComp.organization_id == uuid.UUID(ORG_A))).all()
            leads = session.scalars(select(models.Lead).where(models.Lead.organization_id == uuid.UUID(ORG_A))).all()
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.action.like("import.%"))).all()
        self.assertEqual(len(listings), 1)
        self.assertEqual(len(comps), 1)
        self.assertEqual(len(leads), 1)
        self.assertGreaterEqual(len(audits), 5)


if __name__ == "__main__":
    unittest.main()
