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


class DealRadarTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="actor-deals@example.test", full_name="Actor", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.Listing(id=uuid.UUID("00000000-0000-0000-0000-000000000801"), organization_id=uuid.UUID(ORG_B), title="Org B Deal", area="Mulyosari", price=700_000_000, property_type="house", status="ACTIVE"),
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

    def seed_comps(self, area: str = "Mulyosari") -> None:
        for price in [1_000_000_000, 1_050_000_000, 950_000_000]:
            response = self.client.post("/sold-comps", headers=self.headers(), json={"area": area, "sold_price": price, "property_type": "house", "land_size": 100, "building_size": 120, "confidence": "MANUAL"})
            self.assertEqual(response.status_code, 200)

    def create_listing(self, price: int, area: str = "Mulyosari") -> str:
        response = self.client.post("/listings", headers=self.headers(), json={"title": f"Listing {price}", "area": area, "price": price, "property_type": "house", "land_size": 100, "building_size": 120, "status": "ACTIVE"})
        self.assertEqual(response.status_code, 200)
        return response.json()["data"]["id"]

    def test_sold_comp_create_and_value_check_insufficient(self) -> None:
        listing_id = self.create_listing(900_000_000, area="Pakuwon")
        result = self.client.post("/value-checks/run", headers=self.headers(), json={"listing_id": listing_id}).json()["data"]
        self.assertEqual(result["result"]["verdict"], "INSUFFICIENT_SOLD_COMPS")
        with self.SessionLocal() as session:
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.action == "value_check.run")).all()
        self.assertEqual(len(audits), 1)

    def test_under_market_and_overpriced_value_checks(self) -> None:
        self.seed_comps()
        under_id = self.create_listing(800_000_000)
        over_id = self.create_listing(1_250_000_000)
        under = self.client.post("/value-checks/run", headers=self.headers(), json={"listing_id": under_id}).json()["data"]
        over = self.client.post("/value-checks/run", headers=self.headers(), json={"listing_id": over_id}).json()["data"]
        self.assertEqual(under["result"]["verdict"], "UNDER_MARKET_STRONG")
        self.assertEqual(under["section"], "BEST_ACTIVE_DEALS")
        self.assertEqual(over["result"]["verdict"], "OVERPRICED")
        self.assertEqual(over["section"], "OVERPRICED")

    def test_deal_radar_sections_and_tenant_scope(self) -> None:
        self.seed_comps()
        self.create_listing(800_000_000)
        self.create_listing(1_250_000_000)
        radar = self.client.get("/deal-radar", headers=self.headers()).json()["data"]
        self.assertEqual(radar["summary"]["BEST_ACTIVE_DEALS"], 1)
        self.assertEqual(radar["summary"]["OVERPRICED"], 1)
        self.assertEqual(radar["summary"]["INSUFFICIENT_EVIDENCE"], 0)
        self.assertIn("not a guaranteed valuation", radar["disclaimer"])

    def test_value_checks_list_tenant_scoped(self) -> None:
        self.seed_comps()
        listing_id = self.create_listing(800_000_000)
        self.client.post("/value-checks/run", headers=self.headers(), json={"listing_id": listing_id})
        with self.SessionLocal() as session:
            session.add(models.ValueCheck(id=uuid.UUID("00000000-0000-0000-0000-000000000802"), organization_id=uuid.UUID(ORG_B), listing_id=uuid.UUID("00000000-0000-0000-0000-000000000801"), verdict="UNDER_MARKET_STRONG", confidence="high", payload={}))
            session.commit()
        checks = self.client.get("/value-checks", headers=self.headers()).json()["data"]
        self.assertEqual(len(checks), 1)


if __name__ == "__main__":
    unittest.main()
