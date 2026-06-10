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


class WabaApprovalFlowTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug="org-a", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug="org-b", status="ACTIVE"),
                    models.User(id=uuid.UUID(ACTOR), organization_id=uuid.UUID(ORG_A), email="actor-waba@example.test", full_name="Actor", role_name="BRANCH_MANAGER", status="ACTIVE"),
                    models.Conversation(id=uuid.UUID("00000000-0000-0000-0000-000000000701"), organization_id=uuid.UUID(ORG_B), channel="WABA", status="NEEDS_REPLY"),
                    models.MessageDraft(id=uuid.UUID("00000000-0000-0000-0000-000000000702"), organization_id=uuid.UUID(ORG_B), conversation_id=uuid.UUID("00000000-0000-0000-0000-000000000701"), body="Cross tenant", status="WAITING_APPROVAL"),
                    models.Approval(id=uuid.UUID("00000000-0000-0000-0000-000000000703"), organization_id=uuid.UUID(ORG_B), entity_type="message_draft", entity_id=uuid.UUID("00000000-0000-0000-0000-000000000702"), status="WAITING_APPROVAL"),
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

    def test_dev_ingest_creates_conversation_message_event_and_audit(self) -> None:
        response = self.client.post("/waba/webhook/dev-ingest", headers=self.headers(), json={"body": "Ada rumah Mulyosari 1.5M?"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertFalse(payload["outbound_sent"])

        with self.SessionLocal() as session:
            messages = session.scalars(select(models.Message).where(models.Message.organization_id == uuid.UUID(ORG_A))).all()
            events = session.scalars(select(models.WabaEvent).where(models.WabaEvent.organization_id == uuid.UUID(ORG_A))).all()
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.action == "waba.inbound_ingested")).all()
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].direction, "INBOUND")
        self.assertEqual(len(events), 1)
        self.assertEqual(len(audits), 1)

    def test_draft_submit_approve_and_reject_persist_without_send(self) -> None:
        ingest = self.client.post("/waba/webhook/dev-ingest", headers=self.headers(), json={"body": "Minta opsi Pakuwon"}).json()["data"]
        conversation_id = ingest["conversation"]["id"]
        draft = self.client.post(f"/conversations/{conversation_id}/draft-reply", headers=self.headers(), json={"body": "Saya siapkan opsi yang cocok dulu."}).json()["data"]
        self.assertEqual(draft["status"], "DRAFT")
        submitted = self.client.post(f"/message-drafts/{draft['id']}/submit-for-approval", headers=self.headers()).json()["data"]
        approval_id = submitted["approval"]["id"]
        self.assertEqual(submitted["approval"]["status"], "WAITING_APPROVAL")
        approved = self.client.post(f"/approvals/{approval_id}/approve", headers=self.headers()).json()["data"]
        self.assertEqual(approved["status"], "APPROVED")
        self.assertFalse(approved["outbound_sent"])

        draft_2 = self.client.post(f"/conversations/{conversation_id}/draft-reply", headers=self.headers(), json={"body": "Alternate draft"}).json()["data"]
        approval_2 = self.client.post(f"/message-drafts/{draft_2['id']}/submit-for-approval", headers=self.headers()).json()["data"]["approval"]
        rejected = self.client.post(f"/approvals/{approval_2['id']}/reject", headers=self.headers(), json={"reason": "too vague"}).json()["data"]
        self.assertEqual(rejected["status"], "REJECTED")
        self.assertEqual(rejected["send_blocked_reason"], "send_endpoint_not_implemented_in_mvp")

        with self.SessionLocal() as session:
            drafts = session.scalars(select(models.MessageDraft).where(models.MessageDraft.organization_id == uuid.UUID(ORG_A))).all()
            approvals = session.scalars(select(models.Approval).where(models.Approval.organization_id == uuid.UUID(ORG_A))).all()
            audits = session.scalars(select(models.AuditLog).where(models.AuditLog.entity_type.in_(["message_draft", "approval"]))).all()
        self.assertEqual({draft.status for draft in drafts}, {"APPROVED", "REJECTED"})
        self.assertEqual({approval.status for approval in approvals}, {"APPROVED", "REJECTED"})
        self.assertGreaterEqual(len(audits), 4)

    def test_org_a_cannot_approve_org_b_approval(self) -> None:
        response = self.client.post("/approvals/00000000-0000-0000-0000-000000000703/approve", headers=self.headers())
        self.assertEqual(response.status_code, 404)

    def test_no_outbound_send_endpoint_exists(self) -> None:
        paths = {route.path for route in app.routes}
        forbidden = [path for path in paths if "send" in path.lower()]
        self.assertEqual(forbidden, [])


if __name__ == "__main__":
    unittest.main()
