from __future__ import annotations

import os
import uuid
from contextlib import contextmanager
from typing import Iterator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import core as models
from app.dependencies import get_db
from app.main import app
from app.services.auth_service import AuthService


ORG_A = "00000000-0000-0000-0000-000000013001"
ORG_B = "00000000-0000-0000-0000-000000013002"
BRANCH_A = "00000000-0000-0000-0000-000000013011"
BRANCH_B = "00000000-0000-0000-0000-000000013012"
MANAGER_A = "00000000-0000-0000-0000-000000013101"
AGENT_A = "00000000-0000-0000-0000-000000013201"
AGENT_B = "00000000-0000-0000-0000-000000013202"
SUPER_USER = "00000000-0000-0000-0000-000000013901"
PASSWORD = "CorrectHorse123!"


class AuthTestCaseMixin:
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as session:
            session.add_all(
                [
                    models.Organization(id=uuid.UUID(ORG_A), name="Org A", slug=f"org-a-{uuid.uuid4()}", status="ACTIVE"),
                    models.Organization(id=uuid.UUID(ORG_B), name="Org B", slug=f"org-b-{uuid.uuid4()}", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_A), organization_id=uuid.UUID(ORG_A), name="East", status="ACTIVE"),
                    models.Branch(id=uuid.UUID(BRANCH_B), organization_id=uuid.UUID(ORG_A), name="West", status="ACTIVE"),
                ]
            )
            session.commit()
            auth = AuthService(session)
            auth.create_user_with_password(
                {
                    "id": MANAGER_A,
                    "organization_id": ORG_A,
                    "branch_id": BRANCH_A,
                    "email": "manager-a@example.test",
                    "full_name": "Manager A",
                    "role_name": "BRANCH_MANAGER",
                    "password": PASSWORD,
                }
            )
            auth.create_user_with_password(
                {
                    "id": AGENT_A,
                    "organization_id": ORG_A,
                    "branch_id": BRANCH_A,
                    "email": "agent-a@example.test",
                    "full_name": "Agent A",
                    "role_name": "AGENT",
                    "password": PASSWORD,
                }
            )
            auth.create_user_with_password(
                {
                    "id": AGENT_B,
                    "organization_id": ORG_A,
                    "branch_id": BRANCH_B,
                    "email": "agent-b@example.test",
                    "full_name": "Agent B",
                    "role_name": "AGENT",
                    "password": PASSWORD,
                }
            )
            auth.create_user_with_password(
                {
                    "id": SUPER_USER,
                    "organization_id": ORG_A,
                    "email": "super@example.test",
                    "full_name": "Super Admin",
                    "role_name": "SUPER_ADMIN",
                    "password": PASSWORD,
                }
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

    def login(self, email: str, *, client: TestClient | None = None, branch_id: str | None = BRANCH_A) -> tuple[TestClient, str]:
        client = client or self.client
        response = client.post("/auth/login", json={"email": email, "password": PASSWORD, "organization_id": ORG_A, "branch_id": branch_id})
        assert response.status_code == 200, response.text
        return client, response.json()["data"]["csrf_token"]


@contextmanager
def production_env() -> Iterator[None]:
    old = os.environ.get("APP_ENV")
    os.environ["APP_ENV"] = "production"
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("APP_ENV", None)
        else:
            os.environ["APP_ENV"] = old
