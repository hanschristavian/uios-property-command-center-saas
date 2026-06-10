from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import core as models


ModelT = TypeVar("ModelT")


def to_uuid(value: Any) -> uuid.UUID | None:
    if value is None or value == "":
        return None
    if isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(str(value))


def to_datetime(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def model_to_dict(row: Any) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for column in row.__table__.columns:
        attr_name = row.__mapper__.get_property_by_column(column).key
        value = getattr(row, attr_name)
        if isinstance(value, uuid.UUID):
            result[column.name] = str(value)
        elif isinstance(value, datetime):
            result[column.name] = value.isoformat()
        else:
            result[column.name] = value
    return result


class TenantRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, db: Session):
        self.db = db

    def _org_uuid(self, organization_id: str | uuid.UUID) -> uuid.UUID:
        return to_uuid(organization_id)  # type: ignore[return-value]

    def list(self, organization_id: str | uuid.UUID, *, limit: int = 200) -> list[dict[str, Any]]:
        stmt = select(self.model).where(self.model.organization_id == self._org_uuid(organization_id)).limit(limit)  # type: ignore[attr-defined]
        return [model_to_dict(row) for row in self.db.scalars(stmt).all()]

    def get(self, organization_id: str | uuid.UUID, item_id: str | uuid.UUID) -> dict[str, Any] | None:
        stmt = select(self.model).where(self.model.organization_id == self._org_uuid(organization_id), self.model.id == to_uuid(item_id))  # type: ignore[attr-defined]
        row = self.db.scalars(stmt).first()
        return model_to_dict(row) if row else None

    def get_model(self, organization_id: str | uuid.UUID, item_id: str | uuid.UUID) -> ModelT | None:
        stmt = select(self.model).where(self.model.organization_id == self._org_uuid(organization_id), self.model.id == to_uuid(item_id))  # type: ignore[attr-defined]
        return self.db.scalars(stmt).first()

    def create(self, organization_id: str | uuid.UUID, payload: dict[str, Any], *, actor_id: str | uuid.UUID | None = None, branch_id: str | uuid.UUID | None = None) -> dict[str, Any]:
        data = self._clean_payload(payload)
        data["organization_id"] = self._org_uuid(organization_id)
        if "branch_id" in self.model.__table__.columns and data.get("branch_id") is None and branch_id:
            data["branch_id"] = to_uuid(branch_id)
        if "created_by" in self.model.__table__.columns and actor_id:
            data["created_by"] = to_uuid(actor_id)
        if "updated_by" in self.model.__table__.columns and actor_id:
            data["updated_by"] = to_uuid(actor_id)
        row = self.model(**data)
        self.db.add(row)
        self.db.flush()
        self.db.refresh(row)
        return model_to_dict(row)

    def update(self, organization_id: str | uuid.UUID, item_id: str | uuid.UUID, payload: dict[str, Any], *, actor_id: str | uuid.UUID | None = None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        row = self.get_model(organization_id, item_id)
        if row is None:
            return None, None
        before = model_to_dict(row)
        data = self._clean_payload(payload, allow_id=False)
        if "updated_by" in self.model.__table__.columns and actor_id:
            data["updated_by"] = to_uuid(actor_id)
        for key, value in data.items():
            setattr(row, key, value)
        self.db.flush()
        self.db.refresh(row)
        return before, model_to_dict(row)

    def _clean_payload(self, payload: dict[str, Any], *, allow_id: bool = True) -> dict[str, Any]:
        props_by_key = {prop.key: prop for prop in self.model.__mapper__.attrs if hasattr(prop, "columns")}
        columns_by_name = {prop.columns[0].name: prop for prop in props_by_key.values()}
        data: dict[str, Any] = {}
        for key, value in payload.items():
            prop = props_by_key.get(key) or columns_by_name.get(key)
            if value is None or prop is None:
                continue
            if key == "id" and not allow_id:
                continue
            column = prop.columns[0]
            is_uuid_column = bool(getattr(column.type, "as_uuid", False)) or "UUID" in str(column.type).upper()
            if is_uuid_column or key in {"created_by", "updated_by", "actor_id", "requested_by", "decided_by"}:
                data[prop.key] = to_uuid(value)
            elif isinstance(value, str) and (key.endswith("_at") or key in {"sold_at", "source_timestamp"}):
                data[prop.key] = to_datetime(value)
            else:
                data[prop.key] = value
        return data


class OrganizationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_current(self, organization_id: str | uuid.UUID) -> dict[str, Any] | None:
        row = self.db.get(models.Organization, to_uuid(organization_id))
        return model_to_dict(row) if row else None

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        data = {key: value for key, value in payload.items() if key in models.Organization.__table__.columns}
        if data.get("id"):
            data["id"] = to_uuid(data["id"])
        row = models.Organization(**data)
        self.db.add(row)
        self.db.flush()
        self.db.refresh(row)
        return model_to_dict(row)


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self, organization_id: str | uuid.UUID, *, agents_only: bool = False, limit: int = 200) -> list[dict[str, Any]]:
        stmt = select(models.User).where(models.User.organization_id == to_uuid(organization_id)).limit(limit)
        if agents_only:
            stmt = stmt.where(models.User.role_name == "AGENT")
        return [self._public(row) for row in self.db.scalars(stmt).all()]

    def get(self, organization_id: str | uuid.UUID, item_id: str | uuid.UUID) -> dict[str, Any] | None:
        stmt = select(models.User).where(models.User.organization_id == to_uuid(organization_id), models.User.id == to_uuid(item_id))
        row = self.db.scalars(stmt).first()
        return self._public(row) if row else None

    def create(self, organization_id: str | uuid.UUID, payload: dict[str, Any]) -> dict[str, Any]:
        data = {key: value for key, value in payload.items() if key in models.User.__table__.columns}
        data["organization_id"] = to_uuid(organization_id)
        for key in ("id", "organization_id", "branch_id", "created_by", "updated_by"):
            if data.get(key):
                data[key] = to_uuid(data[key])
        row = models.User(**data)
        self.db.add(row)
        self.db.flush()
        self.db.refresh(row)
        return self._public(row)

    def _public(self, row: models.User) -> dict[str, Any]:
        data = model_to_dict(row)
        data.pop("password_hash", None)
        return data


class AuditLogsRepository(TenantRepository[models.AuditLog]):
    model = models.AuditLog

    def create_event(self, organization_id: str | uuid.UUID, *, actor_id: str | uuid.UUID | None, action: str, entity_type: str, entity_id: str | uuid.UUID | None = None, before: dict[str, Any] | None = None, after: dict[str, Any] | None = None, blocked_reason: str | None = None) -> dict[str, Any]:
        row = models.AuditLog(
            organization_id=to_uuid(organization_id),
            actor_id=to_uuid(actor_id) if actor_id else None,
            action=action,
            entity_type=entity_type,
            entity_id=to_uuid(entity_id) if entity_id else None,
            before=before,
            after=after,
            blocked_reason=blocked_reason,
        )
        self.db.add(row)
        self.db.flush()
        self.db.refresh(row)
        event = model_to_dict(row)
        event["outbound_sent"] = False
        return event
