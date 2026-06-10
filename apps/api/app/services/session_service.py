from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import core as models
from app.repositories.base import model_to_dict, to_uuid


def _hash(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class SessionService:
    """SaaS session-control foundation; not a production auth provider."""

    def __init__(self, db: Session):
        self.db = db

    def create_session(
        self,
        *,
        organization_id: str,
        user_id: str,
        branch_id: str | None = None,
        email: str | None = None,
        device_fingerprint: str | None = None,
        user_agent: str | None = None,
        ip_address: str | None = None,
        single_active_session: bool = True,
        block_unknown_device: bool = False,
    ) -> dict[str, Any]:
        user = self.db.scalars(
            select(models.User).where(models.User.organization_id == to_uuid(organization_id), models.User.id == to_uuid(user_id))
        ).first()
        if user is None:
            self._login_event(
                organization_id=organization_id,
                branch_id=branch_id,
                user_id=None,
                email=email,
                event_type="LOGIN_FAILED",
                reason="user_not_found",
                device_fingerprint=device_fingerprint,
                user_agent=user_agent,
                ip_address=ip_address,
            )
            raise ValueError("user_not_found")
        if block_unknown_device:
            self._login_event(
                organization_id=organization_id,
                branch_id=branch_id or (str(user.branch_id) if user.branch_id else None),
                user_id=user_id,
                email=email or user.email,
                event_type="UNKNOWN_DEVICE_BLOCKED",
                reason="block_unknown_device_placeholder",
                device_fingerprint=device_fingerprint,
                user_agent=user_agent,
                ip_address=ip_address,
            )
            raise ValueError("unknown_device_blocked")
        if single_active_session:
            self.revoke_active_sessions(organization_id, user_id, reason="new_login_single_active_session")
        token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        row = models.UserSession(
            organization_id=to_uuid(organization_id),
            branch_id=to_uuid(branch_id) if branch_id else user.branch_id,
            user_id=user.id,
            session_token_hash=_hash(token) or "",
            device_fingerprint_hash=_hash(device_fingerprint),
            user_agent=user_agent,
            ip_hash=_hash(ip_address),
            status="ACTIVE",
            created_at=now,
            last_seen_at=now,
        )
        self.db.add(row)
        self.db.flush()
        self._login_event(
            organization_id=organization_id,
            branch_id=str(row.branch_id) if row.branch_id else None,
            user_id=str(user.id),
            email=email or user.email,
            event_type="LOGIN_SUCCESS",
            reason=None,
            device_fingerprint=device_fingerprint,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        result = model_to_dict(row)
        result["session_token"] = token
        result["token_warning"] = "Dev-only session token; production auth provider is not implemented."
        return result

    def revoke_active_sessions(self, organization_id: str, user_id: str, *, reason: str) -> int:
        rows = self.db.scalars(
            select(models.UserSession).where(
                models.UserSession.organization_id == to_uuid(organization_id),
                models.UserSession.user_id == to_uuid(user_id),
                models.UserSession.status == "ACTIVE",
            )
        ).all()
        now = datetime.now(timezone.utc)
        for row in rows:
            row.status = "REVOKED"
            row.revoked_at = now
            row.revoke_reason = reason
            self._login_event(
                organization_id=organization_id,
                branch_id=str(row.branch_id) if row.branch_id else None,
                user_id=str(row.user_id),
                email=None,
                event_type="SESSION_REVOKED",
                reason=reason,
                device_fingerprint=None,
                user_agent=row.user_agent,
                ip_address=None,
            )
        self.db.flush()
        return len(rows)

    def force_logout_user(self, organization_id: str, branch_id: str | None, user_id: str, *, actor_id: str, reason: str = "admin_force_logout") -> dict[str, Any]:
        target = self.db.scalars(
            select(models.User).where(models.User.organization_id == to_uuid(organization_id), models.User.id == to_uuid(user_id))
        ).first()
        if target is None:
            raise ValueError("user_not_found")
        if branch_id and str(target.branch_id or "") != branch_id:
            raise PermissionError("cross_branch_force_logout_blocked")
        count = self.revoke_active_sessions(organization_id, user_id, reason=reason)
        return {"user_id": user_id, "revoked_sessions": count, "actor_id": actor_id, "reason": reason}

    def active_sessions_for_branch(self, organization_id: str, branch_id: str | None) -> list[dict[str, Any]]:
        stmt = select(models.UserSession).where(models.UserSession.organization_id == to_uuid(organization_id), models.UserSession.status == "ACTIVE")
        if branch_id:
            stmt = stmt.where(models.UserSession.branch_id == to_uuid(branch_id))
        return [model_to_dict(row) for row in self.db.scalars(stmt).all()]

    def active_session_for_user(self, organization_id: str, user_id: str) -> dict[str, Any] | None:
        row = self.db.scalars(
            select(models.UserSession)
            .where(models.UserSession.organization_id == to_uuid(organization_id), models.UserSession.user_id == to_uuid(user_id), models.UserSession.status == "ACTIVE")
            .order_by(models.UserSession.created_at.desc())
        ).first()
        return model_to_dict(row) if row else None

    def _login_event(
        self,
        *,
        organization_id: str | None,
        branch_id: str | None,
        user_id: str | None,
        email: str | None,
        event_type: str,
        reason: str | None,
        device_fingerprint: str | None,
        user_agent: str | None,
        ip_address: str | None,
    ) -> None:
        self.db.add(
            models.LoginEvent(
                organization_id=to_uuid(organization_id) if organization_id else None,
                branch_id=to_uuid(branch_id) if branch_id else None,
                user_id=to_uuid(user_id) if user_id else None,
                email=email,
                event_type=event_type,
                device_fingerprint_hash=_hash(device_fingerprint),
                ip_hash=_hash(ip_address),
                user_agent=user_agent,
                reason=reason,
            )
        )
        self.db.flush()
