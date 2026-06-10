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


class AgentSearchApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="agent-search@example.test", full_name="Actor", role_name="AGENT", status="ACTIVE"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000801"), organization_id=uuid.UUID(ORG_A), title="Rumah Mulyosari A", area="Mulyosari", price=1_300_000_000, property_type="house", status="ACTIVE"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000802"), organization_id=uuid.UUID(ORG_A), title="Rumah Manyar", area="Manyar", price=1_450_000_000, property_type="house", status="ACTIVE"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000803"), organization_id=uuid.UUID(ORG_A), title="Rumah Mulyosari Sold", area="Mulyosari", price=1_250_000_000, property_type="house", status="SOLD"),
                    models.BuyerRequest(id=uuid.UUID("00000000-0000-0000-0000-000000000901"), organization_id=uuid.UUID(ORG_A), preferred_area="Pakuwon", budget_min=1_500_000_000, budget_max=2_000_000_000, property_type="house", status="OPEN", request_type="BUYER"),
                    models.SoldComp(id=uuid.UUID("00000000-0000-0000-0000-000000000902"), organization_id=uuid.UUID(ORG_A), area="Mulyosari", sold_price=1_250_000_000, property_type="house", confidence="MANUAL"),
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

    def test_listing_buyer_request_and_sold_comp_search_params(self) -> None:
        listings = self.client.get("/search/listings", headers=self.headers(), params={"area": "Surabaya Timur", "budget": "1-1.5M", "limit": 1}).json()["data"]
        self.assertEqual(listings["summary"]["count"], 1)
        self.assertTrue(listings["summary"]["bounded"])
        self.assertEqual(listings["summary"]["sold_hidden"], 1)

        full = self.client.get("/search/listings/full", headers=self.headers(), params={"area": "Mulyosari", "budget": "1-1.5M"}).json()["data"]
        self.assertTrue(full["query"]["full_context"])

        requests = self.client.get("/search/buyer-requests", headers=self.headers(), params={"area": "Pakuwon", "budget": "1.5-2M"}).json()["data"]
        self.assertEqual(requests["results"][0]["preferred_area"], "Pakuwon")

        comps = self.client.get("/search/sold-comps", headers=self.headers(), params={"area": "Mulyosari", "budget": "1-1.5M"}).json()["data"]
        self.assertEqual(comps["summary"]["source"], "sold_comps_only")
        self.assertEqual(comps["results"][0]["sold_price"], 1_250_000_000)


if __name__ == "__main__":
    unittest.main()
