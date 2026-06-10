from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timedelta, timezone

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
ORG_EMPTY = "00000000-0000-0000-0000-000000000003"
BRANCH_A = "00000000-0000-0000-0000-000000000201"
BRANCH_B = "00000000-0000-0000-0000-000000000202"
ACTOR = "00000000-0000-0000-0000-000000000101"
AGENT = "00000000-0000-0000-0000-000000000102"


class AnalyticsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        now = datetime.now(timezone.utc)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_EMPTY), name="Empty", slug="empty", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_A), organization_id=uuid.UUID(ORG_A), name="East", city="Surabaya", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_B), organization_id=uuid.UUID(ORG_A), name="West", city="Surabaya", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="manager-analytics@example.test", full_name="Manager", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.User(id=uuid.UUID(AGENT), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), email="agent-analytics@example.test", full_name="Agent", role_name="AGENT", status="ACTIVE"),
                    models.Lead(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), owner_id=uuid.UUID(AGENT), lifecycle_stage="NEW", status="HOT", score=10),
                    models.Lead(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), lifecycle_stage="QUALIFYING", status="WARM", score=30),
                    models.Lead(organization_id=uuid.UUID(ORG_B), lifecycle_stage="NEW", status="HOT", score=10),
                    models.Task(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), title="Overdue A", assigned_user_id=uuid.UUID(AGENT), due_at=now - timedelta(days=1), task_type="FOLLOW_UP", status="OPEN"),
                    models.Task(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_B), title="Overdue B", due_at=now - timedelta(days=1), task_type="FOLLOW_UP", status="OPEN"),
                    models.Task(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), title="Survey", due_at=now, task_type="SURVEY", status="OPEN"),
                    models.Conversation(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), channel="WABA", status="NEEDS_REPLY"),
                    models.Approval(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), entity_type="message_draft", entity_id=uuid.uuid4(), status="WAITING_APPROVAL"),
                    models.Listing(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), title="Mulyosari", area="Mulyosari", price=1_000_000_000, property_type="house", status="ACTIVE"),
                    models.BuyerRequest(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), preferred_area="Mulyosari", budget_min=900_000_000, budget_max=1_300_000_000, property_type="house", status="OPEN"),
                    models.SoldComp(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), area="Mulyosari", sold_price=1_000_000_000, property_type="house"),
                    models.ValueCheck(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), listing_id=uuid.uuid4(), verdict="UNDER_MARKET_STRONG", confidence="medium", payload={}),
                    models.ImportJob(id=uuid.UUID("00000000-0000-0000-0000-000000000901"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), source_type="SUPERVISED_JSON", import_type="listings", status="PREVIEWED"),
                    models.ImportFile(id=uuid.UUID("00000000-0000-0000-0000-000000000902"), organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), import_job_id=uuid.UUID("00000000-0000-0000-0000-000000000901"), filename="demo.json", status="PREVIEWED"),
                    models.ImportRow(organization_id=uuid.UUID(ORG_A), branch_id=uuid.UUID(BRANCH_A), import_file_id=uuid.UUID("00000000-0000-0000-0000-000000000902"), row_number=1, raw_payload={}, status="WARNING"),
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

    def headers(self, org: str = ORG_A, branch: str | None = BRANCH_A) -> dict[str, str]:
        headers = {"X-Organization-Id": org, "X-Actor-Id": ACTOR}
        if branch:
            headers["X-Branch-Id"] = branch
        return headers

    def test_branch_analytics_is_branch_scoped(self) -> None:
        data = self.client.get("/analytics/branch", headers=self.headers(branch=BRANCH_A)).json()["data"]
        self.assertEqual(data["overdue_followups"], 1)
        self.assertEqual(data["survey_tasks"], 1)
        self.assertEqual(data["waba_needs_reply"], 1)
        self.assertEqual(data["approvals_pending"], 1)
        self.assertEqual(data["import_quality"]["WARNING"], 1)
        branch_b = self.client.get("/analytics/branch", headers=self.headers(branch=BRANCH_B)).json()["data"]
        self.assertEqual(branch_b["overdue_followups"], 1)
        self.assertEqual(branch_b["survey_tasks"], 0)
        self.assertEqual(branch_b["waba_needs_reply"], 0)
        self.assertEqual(branch_b["import_quality"], {})

    def test_agent_dashboard_is_branch_scoped_and_surfaces_leakage(self) -> None:
        data = self.client.get("/dashboard/agent", headers=self.headers(branch=BRANCH_A)).json()["data"]
        self.assertEqual(data["branch_id"], BRANCH_A)
        self.assertEqual(data["leads_by_status"]["HOT"], 1)
        self.assertEqual(data["leads_by_status"]["WARM"], 1)
        self.assertEqual(data["leakage_summary"]["unowned_leads_count"], 1)
        self.assertEqual(data["leakage_summary"]["stale_leads_count"], 2)
        self.assertEqual(data["leakage_summary"]["import_warnings_count"], 1)
        self.assertEqual(data["operator_workflow_status"][-1]["status"], "DISABLED")

        branch_b = self.client.get("/dashboard/agent", headers=self.headers(branch=BRANCH_B)).json()["data"]
        self.assertEqual(branch_b["branch_id"], BRANCH_B)
        self.assertEqual(branch_b["leads_by_status"], {})
        self.assertEqual(branch_b["leakage_summary"]["unowned_leads_count"], 0)
        self.assertEqual(branch_b["leakage_summary"]["overdue_followups_count"], 1)

    def test_hq_rollup_is_tenant_scoped(self) -> None:
        data = self.client.get("/analytics/hq", headers=self.headers(branch=None)).json()["data"]
        self.assertEqual(len(data["branch_comparison"]), 2)
        self.assertEqual(data["pipeline"]["leads_by_status"]["HOT"], 1)
        self.assertEqual({branch["name"] for branch in data["branch_comparison"]}, {"East", "West"})
        org_b = self.client.get("/analytics/hq", headers=self.headers(org=ORG_B, branch=None)).json()["data"]
        self.assertEqual(org_b["branch_comparison"], [])
        self.assertEqual(org_b["pipeline"]["leads_by_status"]["HOT"], 1)

    def test_agent_and_area_analytics(self) -> None:
        agents = self.client.get("/analytics/agents", headers=self.headers()).json()["data"]
        areas = self.client.get("/analytics/areas", headers=self.headers()).json()["data"]
        self.assertEqual(agents["agents"][0]["owned_leads"], 1)
        self.assertEqual(areas["areas"][0]["area"], "Mulyosari")
        self.assertEqual(areas["areas"][0]["sold_comp_evidence_count"], 1)

    def test_empty_data_safe(self) -> None:
        data = self.client.get("/analytics/pipeline", headers=self.headers(org=ORG_EMPTY, branch=None)).json()["data"]
        self.assertEqual(data["leads_by_stage"], {})
        self.assertEqual(data["listings_by_status"], {})
        imports = self.client.get("/analytics/import-quality", headers=self.headers(org=ORG_EMPTY, branch=None)).json()["data"]
        self.assertEqual(imports["rows_by_status"], {})

    def test_required_analytics_endpoints_are_registered(self) -> None:
        paths = {route.path for route in app.routes}
        for path in [
            "/analytics/branch",
            "/analytics/hq",
            "/analytics/agents",
            "/analytics/areas",
            "/analytics/pipeline",
            "/analytics/import-quality",
        ]:
            self.assertIn(path, paths)


if __name__ == "__main__":
    unittest.main()
