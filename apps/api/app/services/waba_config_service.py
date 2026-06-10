from __future__ import annotations

import hashlib
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import core as models
from app.repositories.audit_logs_repository import AuditLogsRepository
from app.repositories.base import model_to_dict, to_uuid


def hash_optional_secret(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class WabaBranchConfigService:
    """Receive-only WABA tenant mapping; no Meta API and no send path."""

    def __init__(self, db: Session):
        self.db = db

    def list_configs(self, organization_id: str, branch_id: str | None = None) -> list[dict[str, Any]]:
        stmt = select(models.WabaBranchConfig).where(models.WabaBranchConfig.organization_id == to_uuid(organization_id))
        if branch_id:
            stmt = stmt.where(models.WabaBranchConfig.branch_id == to_uuid(branch_id))
        return [model_to_dict(row) | {"outbound_enabled": False} for row in self.db.scalars(stmt).all()]

    def get_config(self, organization_id: str, config_id: str) -> dict[str, Any] | None:
        row = self.db.scalars(
            select(models.WabaBranchConfig).where(models.WabaBranchConfig.organization_id == to_uuid(organization_id), models.WabaBranchConfig.id == to_uuid(config_id))
        ).first()
        return (model_to_dict(row) | {"outbound_enabled": False}) if row else None

    def create_config(self, organization_id: str, branch_id: str, payload: dict[str, Any], *, actor_id: str) -> dict[str, Any]:
        row = models.WabaBranchConfig(
            organization_id=to_uuid(organization_id),
            branch_id=to_uuid(branch_id),
            display_name=payload.get("display_name") or "Branch WABA Receive-Only",
            waba_business_account_id=payload.get("waba_business_account_id"),
            phone_number_id=payload.get("phone_number_id"),
            phone_display_number=payload.get("phone_display_number"),
            webhook_verify_token_hash=payload.get("webhook_verify_token_hash") or hash_optional_secret(payload.get("webhook_verify_token")),
            status=payload.get("status") or "RECEIVE_ONLY",
            inbound_enabled=bool(payload.get("inbound_enabled", True)),
            outbound_enabled=False,
            metadata_json=payload.get("metadata") or {"send_policy": "disabled_in_slice_12"},
        )
        self.db.add(row)
        self.db.flush()
        result = model_to_dict(row) | {"outbound_enabled": False}
        AuditLogsRepository(self.db).create_event(
            organization_id,
            actor_id=actor_id,
            action="waba_branch_config.created",
            entity_type="waba_branch_config",
            entity_id=result["id"],
            after=result,
        )
        return result

    def update_config(self, organization_id: str, config_id: str, payload: dict[str, Any], *, actor_id: str) -> dict[str, Any] | None:
        row = self.db.scalars(
            select(models.WabaBranchConfig).where(models.WabaBranchConfig.organization_id == to_uuid(organization_id), models.WabaBranchConfig.id == to_uuid(config_id))
        ).first()
        if row is None:
            return None
        before = model_to_dict(row) | {"outbound_enabled": False}
        allowed = {"display_name", "waba_business_account_id", "phone_number_id", "phone_display_number", "status", "inbound_enabled", "metadata"}
        for key, value in payload.items():
            if key not in allowed or value is None:
                continue
            if key == "metadata":
                row.metadata_json = value
            else:
                setattr(row, key, value)
        if payload.get("webhook_verify_token"):
            row.webhook_verify_token_hash = hash_optional_secret(payload.get("webhook_verify_token"))
        row.outbound_enabled = False
        self.db.flush()
        result = model_to_dict(row) | {"outbound_enabled": False}
        AuditLogsRepository(self.db).create_event(
            organization_id,
            actor_id=actor_id,
            action="waba_branch_config.updated",
            entity_type="waba_branch_config",
            entity_id=result["id"],
            before=before,
            after=result,
        )
        return result

    def resolve_phone_number(self, phone_number_id: str) -> dict[str, Any] | None:
        row = self.db.scalars(select(models.WabaBranchConfig).where(models.WabaBranchConfig.phone_number_id == phone_number_id)).first()
        if row is None:
            return None
        result = model_to_dict(row) | {"outbound_enabled": False}
        if not row.inbound_enabled or row.status not in {"RECEIVE_ONLY", "LIVE_MANUAL_SEND_DISABLED"}:
            result["blocked_reason"] = "waba_inbound_not_enabled_for_branch"
        return result
