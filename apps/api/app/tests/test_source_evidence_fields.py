from __future__ import annotations

import unittest
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import core as models
from app.dependencies import get_db
from app.main import app


ORG_A = "00000000-0000-0000-0000-000000000001"
ACTOR = "00000000-0000-0000-0000-000000000101"


class SourceEvidenceFieldsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="source@example.test", full_name="Actor", role_name="AGENT", status="ACTIVE"),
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

    def test_listing_detail_returns_raw_source_evidence_but_list_does_not(self) -> None:
        payload = {
            "title": "Rumah Mulyosari Source",
            "area": "Mulyosari",
            "price": 1_500_000_000,
            "property_type": "house",
            "status": "ACTIVE",
            "source_message_key": "chat-1/msg-99",
            "source_chat": "Broker Group A",
            "source_sender": "Agent X",
            "source_timestamp": "2026-05-22T08:00:00+00:00",
            "raw_post_text": "Rumah Mulyosari harga 1.5M LT 120 LB 90",
            "import_batch_id": "batch-listing-1",
            "source_hash": "hash-listing",
            "repost_group_key": "unit-a",
            "duplicate_group_key": "unit-a",
            "sold_suppression_key": "message:chat-1/msg-99",
            "source_confidence": "IMPORTED_TEXT",
        }
        created = self.client.post("/listings", headers=self.headers(), json=payload)
        self.assertEqual(created.status_code, 200)
        listing_id = created.json()["data"]["id"]

        detail = self.client.get(f"/listings/{listing_id}", headers=self.headers()).json()["data"]
        self.assertEqual(detail["source_message_key"], "chat-1/msg-99")
        self.assertEqual(detail["raw_post_text"], payload["raw_post_text"])
        self.assertEqual(detail["import_batch_id"], "batch-listing-1")

        listing_rows = self.client.get("/listings", headers=self.headers()).json()["data"]
        self.assertNotIn("raw_post_text", listing_rows[0])
        self.assertTrue(listing_rows[0]["has_raw_post_text"])
        self.assertEqual(listing_rows[0]["source_chat"], "Broker Group A")

    def test_buyer_request_sold_comp_and_lead_source_evidence_persist(self) -> None:
        buyer = self.client.post(
            "/buyer-requests",
            headers=self.headers(),
            json={
                "preferred_area": "Pakuwon",
                "budget_min": 1_500_000_000,
                "budget_max": 2_000_000_000,
                "property_type": "house",
                "status": "OPEN",
                "request_type": "BUYER",
                "source_message_key": "buyer/msg-1",
                "raw_post_text": "Cari rumah Pakuwon budget 1.5-2M",
                "import_batch_id": "buyer-batch",
            },
        ).json()["data"]
        buyer_detail = self.client.get(f"/buyer-requests/{buyer['id']}", headers=self.headers()).json()["data"]
        self.assertEqual(buyer_detail["request_type"], "BUYER")
        self.assertEqual(buyer_detail["raw_post_text"], "Cari rumah Pakuwon budget 1.5-2M")
        self.assertNotIn("raw_post_text", self.client.get("/buyer-requests", headers=self.headers()).json()["data"][0])

        sold = self.client.post(
            "/sold-comps",
            headers=self.headers(),
            json={
                "area": "Mulyosari",
                "sold_price": 1_250_000_000,
                "property_type": "house",
                "confidence": "IMPORTED_TEXT",
                "source_message_key": "sold/msg-1",
                "sold_comp_fingerprint": "sold-fp-1",
                "source_listing_message_key": "chat-1/msg-99",
                "raw_post_text": "SOLD Rumah Mulyosari 1.25M",
                "evidence_type": "broker_group_sold_evidence_unverified",
            },
        ).json()["data"]
        self.assertEqual(sold["sold_comp_fingerprint"], "sold-fp-1")
        self.assertFalse(sold["valuation_disclaimer_ack"])
        sold_list = self.client.get("/sold-comps", headers=self.headers()).json()["data"][0]
        self.assertNotIn("raw_post_text", sold_list)
        self.assertTrue(sold_list["has_raw_post_text"])


if __name__ == "__main__":
    unittest.main()
