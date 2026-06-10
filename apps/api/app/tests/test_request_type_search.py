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


class RequestTypeSearchTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="request-type@example.test", full_name="Actor", role_name="AGENT", status="ACTIVE"),
                    models.BuyerRequest(id=uuid.UUID("00000000-0000-0000-0000-000000000301"), organization_id=uuid.UUID(ORG_A), preferred_area="Pakuwon", budget_min=1_500_000_000, budget_max=2_000_000_000, property_type="house", status="OPEN", request_type="BUYER"),
                    models.BuyerRequest(id=uuid.UUID("00000000-0000-0000-0000-000000000302"), organization_id=uuid.UUID(ORG_A), preferred_area="Pakuwon", budget_min=80_000_000, budget_max=120_000_000, property_type="house", status="OPEN", request_type="RENTER"),
                    models.BuyerRequest(id=uuid.UUID("00000000-0000-0000-0000-000000000303"), organization_id=uuid.UUID(ORG_A), preferred_area="Pakuwon", budget_min=1_700_000_000, budget_max=1_800_000_000, property_type="house", status="OPEN", request_type="UNKNOWN"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000401"), organization_id=uuid.UUID(ORG_A), title="Sale Listing", area="Pakuwon", price=1_700_000_000, property_type="house", status="ACTIVE"),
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

    def test_buyer_renter_and_unknown_filters_are_explicit(self) -> None:
        buyer = self.client.get("/search/buyer-requests", headers=self.headers(), params={"area": "Pakuwon", "budget": "1.5-2M"}).json()["data"]
        self.assertEqual([row["request_type"] for row in buyer["results"]], ["BUYER"])

        renter = self.client.get("/search/buyer-requests", headers=self.headers(), params={"area": "Pakuwon", "budget": "80-120jt", "request_type": "RENTER"}).json()["data"]
        self.assertEqual([row["request_type"] for row in renter["results"]], ["RENTER"])

        without_unknown = self.client.get("/search/buyer-requests", headers=self.headers(), params={"area": "Pakuwon", "budget": "1.5-2M"}).json()["data"]
        self.assertNotIn("UNKNOWN", [row["request_type"] for row in without_unknown["results"]])

        with_unknown = self.client.get("/search/buyer-requests", headers=self.headers(), params={"area": "Pakuwon", "budget": "1.5-2M", "include_unknown": "true"}).json()["data"]
        self.assertIn("UNKNOWN", [row["request_type"] for row in with_unknown["results"]])

    def test_renter_request_does_not_match_sale_listing_by_default(self) -> None:
        response = self.client.post(
            "/matches/run",
            headers=self.headers(),
            json={"buyer_request_id": "00000000-0000-0000-0000-000000000302", "min_score": 1},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"], [])


if __name__ == "__main__":
    unittest.main()
