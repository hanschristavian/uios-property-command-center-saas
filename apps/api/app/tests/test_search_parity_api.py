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
ORG_B = "00000000-0000-0000-0000-000000000002"
ACTOR = "00000000-0000-0000-0000-000000000101"


class SearchParityApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="search-actor@example.test", full_name="Actor", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000901"), organization_id=uuid.UUID(ORG_A), title="Rumah Mulyosari", area="Mulyosari", price=1_300_000_000, property_type="house", status="ACTIVE"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000902"), organization_id=uuid.UUID(ORG_A), title="Rumah Mulyosari Sold", area="Mulyosari", price=1_200_000_000, property_type="house", status="SOLD"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000903"), organization_id=uuid.UUID(ORG_B), title="Org B Mulyosari", area="Mulyosari", price=1_100_000_000, property_type="house", status="ACTIVE"),
                    models.BuyerRequest(id=uuid.UUID("00000000-0000-0000-0000-000000000904"), organization_id=uuid.UUID(ORG_A), preferred_area="Surabaya Timur", budget_min=1_000_000_000, budget_max=1_500_000_000, property_type="house", status="OPEN", request_type="BUYER"),
                    models.SoldComp(id=uuid.UUID("00000000-0000-0000-0000-000000000905"), organization_id=uuid.UUID(ORG_A), area="Mulyosari", sold_price=1_250_000_000, property_type="house", confidence="MANUAL"),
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

    def headers(self, org: str = ORG_A) -> dict[str, str]:
        return {"X-Organization-Id": org, "X-Actor-Id": ACTOR}

    def test_search_endpoints_are_registered_and_tenant_scoped(self) -> None:
        listing = self.client.get("/search/listings", headers=self.headers(), params={"q": "Mulyosari 1-1.5M"}).json()["data"]
        self.assertEqual([row["title"] for row in listing["results"]], ["Rumah Mulyosari"])
        self.assertEqual(listing["summary"]["sold_hidden"], 1)

        full = self.client.get("/search/listings/full", headers=self.headers(), params={"q": "Mulyosari 1-1.5M"}).json()["data"]
        self.assertEqual(full["query"]["full_context"], True)

        requests = self.client.get("/search/buyer-requests", headers=self.headers(), params={"q": "Surabaya Timur 1-1.5M"}).json()["data"]
        self.assertEqual(requests["results"][0]["preferred_area"], "Surabaya Timur")

        alias = self.client.get("/search/requests", headers=self.headers(), params={"q": "Surabaya Timur 1-1.5M"}).json()["data"]
        self.assertEqual(alias["summary"]["total_matches"], 1)

        comps = self.client.get("/search/sold-comps", headers=self.headers(), params={"q": "Mulyosari 1-1.5M"}).json()["data"]
        self.assertEqual(comps["summary"]["source"], "sold_comps_only")
        self.assertEqual(comps["results"][0]["sold_price"], 1_250_000_000)

        org_b = self.client.get("/search/listings", headers=self.headers(org=ORG_B), params={"q": "Mulyosari 1-1.5M"}).json()["data"]
        self.assertEqual([row["title"] for row in org_b["results"]], ["Org B Mulyosari"])


if __name__ == "__main__":
    unittest.main()
