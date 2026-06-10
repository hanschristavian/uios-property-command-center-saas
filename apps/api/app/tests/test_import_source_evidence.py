from __future__ import annotations

import unittest
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import core as models
from app.dependencies import get_db
from app.main import app


ORG_A = "00000000-0000-0000-0000-000000000001"
ACTOR = "00000000-0000-0000-0000-000000000101"


class ImportSourceEvidenceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="import-source@example.test", full_name="Actor", role_name="AGENT", status="ACTIVE"),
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

    def _preview_commit(self, import_type: str, rows: list[dict]) -> dict:
        preview = self.client.post(f"/imports/{import_type}/preview", headers=self.headers(), json={"rows": rows, "import_batch_id": f"{import_type}-batch"}).json()["data"]
        self.assertGreaterEqual(preview["summary"]["VALID"], 1)
        committed = self.client.post(f"/imports/{import_type}/commit", headers=self.headers(), json={"import_job_id": preview["import_job"]["id"]})
        self.assertEqual(committed.status_code, 200)
        return committed.json()["data"]

    def test_listing_buyer_request_and_sold_comp_import_store_source_evidence(self) -> None:
        self._preview_commit(
            "listings",
            [
                {
                    "raw_text": "Rumah Mulyosari harga 1.5M LT 120 LB 90 KT 3 KM 2",
                    "source_message_key": "listing/msg-1",
                    "source_chat": "Broker Group",
                    "source_sender": "Broker A",
                    "source_timestamp": "2026-05-22T09:00:00+00:00",
                    "duplicate_group_key": "mulyosari-unit-1",
                }
            ],
        )
        listing = self.client.get("/listings", headers=self.headers()).json()["data"][0]
        detail = self.client.get(f"/listings/{listing['id']}", headers=self.headers()).json()["data"]
        self.assertEqual(detail["source_message_key"], "listing/msg-1")
        self.assertEqual(detail["import_batch_id"], "listings-batch")
        self.assertEqual(detail["raw_post_text"], "Rumah Mulyosari harga 1.5M LT 120 LB 90 KT 3 KM 2")
        self.assertNotIn("raw_post_text", listing)

        self._preview_commit(
            "buyer-requests",
            [
                {
                    "preferred_area": "Pakuwon",
                    "budget_min": 80_000_000,
                    "budget_max": 120_000_000,
                    "property_type": "house",
                    "request_type": "RENTER",
                    "raw_post_text": "Butuh sewa rumah Pakuwon budget 80-120jt",
                    "source_message_key": "request/msg-rent",
                    "source_chat": "Buyer Group",
                }
            ],
        )
        request = self.client.get("/buyer-requests", headers=self.headers()).json()["data"][0]
        request_detail = self.client.get(f"/buyer-requests/{request['id']}", headers=self.headers()).json()["data"]
        self.assertEqual(request_detail["request_type"], "RENTER")
        self.assertEqual(request_detail["source_message_key"], "request/msg-rent")
        self.assertIn("Butuh sewa rumah", request_detail["raw_post_text"])

        self._preview_commit(
            "sold-comps",
            [
                {
                    "raw_text": "SOLD Rumah Mulyosari harga 1.25M LT 120",
                    "source_message_key": "sold/msg-1",
                    "source_listing_message_key": "listing/msg-1",
                    "sold_comp_fingerprint": "sold-fp-1",
                }
            ],
        )
        with self.SessionLocal() as session:
            listing_count = session.scalar(select(func.count()).select_from(models.Listing).where(models.Listing.organization_id == uuid.UUID(ORG_A)))
            sold_comp = session.scalars(select(models.SoldComp).where(models.SoldComp.organization_id == uuid.UUID(ORG_A))).first()
            row = session.scalars(select(models.ImportRow).where(models.ImportRow.source_message_key == "sold/msg-1")).first()
        self.assertEqual(listing_count, 1)
        self.assertIsNotNone(sold_comp)
        self.assertEqual(sold_comp.sold_comp_fingerprint, "sold-fp-1")
        self.assertEqual(row.committed_entity_type, "sold_comp")


if __name__ == "__main__":
    unittest.main()
