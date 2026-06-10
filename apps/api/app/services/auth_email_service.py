from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import core as models
from app.repositories.base import model_to_dict, to_uuid
from app.services.auth_service import LOCAL_APP_ENVS, current_app_env


SUPPORTED_AUTH_EMAIL_MODES = {"disabled", "manual", "smtp"}


@dataclass(frozen=True)
class AuthEmailResult:
    event: dict[str, Any]
    delivery_configured: bool
    manual_token_available: bool
    blocked_reason: str | None


def auth_email_mode() -> str:
    mode = os.getenv("AUTH_EMAIL_DELIVERY_MODE", settings.auth_email_delivery_mode).strip().lower()
    return mode if mode in SUPPORTED_AUTH_EMAIL_MODES else "disabled"


def auth_email_manual_mode_allowed() -> bool:
    return current_app_env() in LOCAL_APP_ENVS and auth_email_mode() == "manual"


def _redacted_link(path: str) -> str:
    base_url = os.getenv("AUTH_EMAIL_BASE_URL", settings.auth_email_base_url).rstrip("/")
    return f"{base_url}{path}?token=<display-once-token>"


class AuthEmailService:
    """Auth email delivery foundation.

    This service records auditable auth-email events and redacted previews.
    It does not send live email unless a future provider implementation is
    explicitly added and configured.
    """

    def __init__(self, db: Session):
        self.db = db

    def create_password_reset_event(self, *, user: models.User, token_record: dict[str, Any]) -> AuthEmailResult:
        mode = auth_email_mode()
        subject = "Reset your UIOS Property Command Center password"
        body_preview = (
            "Password reset requested for UIOS Property Command Center. "
            f"Use this link: {_redacted_link('/login')} . "
            "This preview redacts the one-time token."
        )
        return self._create_event(
            organization_id=str(user.organization_id) if user.organization_id else None,
            user_id=str(user.id),
            invite_id=None,
            token_id=token_record.get("id"),
            recipient_email=user.email,
            template_type="PASSWORD_RESET",
            subject=subject,
            body_preview=body_preview,
            mode=mode,
        )

    def create_invite_event(self, *, invite: dict[str, Any]) -> AuthEmailResult:
        mode = auth_email_mode()
        subject = "You are invited to UIOS Property Command Center"
        body_preview = (
            "You have been invited to UIOS Property Command Center. "
            f"Use this link: {_redacted_link('/accept-invite')} . "
            "This preview redacts the one-time token."
        )
        return self._create_event(
            organization_id=invite.get("organization_id"),
            user_id=None,
            invite_id=invite.get("id"),
            token_id=None,
            recipient_email=invite.get("email") or "",
            template_type="USER_INVITE",
            subject=subject,
            body_preview=body_preview,
            mode=mode,
        )

    def list_events(self, *, organization_id: str, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.db.scalars(
            select(models.AuthEmailDeliveryEvent)
            .where(models.AuthEmailDeliveryEvent.organization_id == to_uuid(organization_id))
            .order_by(models.AuthEmailDeliveryEvent.created_at.desc())
            .limit(limit)
        ).all()
        return [self._public_event(row) for row in rows]

    def _create_event(
        self,
        *,
        organization_id: str | None,
        user_id: str | None,
        invite_id: str | None,
        token_id: str | None,
        recipient_email: str,
        template_type: str,
        subject: str,
        body_preview: str,
        mode: str,
    ) -> AuthEmailResult:
        configured = mode == "smtp" and bool(os.getenv("AUTH_SMTP_HOST")) and bool(os.getenv("AUTH_SMTP_USERNAME")) and bool(os.getenv("AUTH_SMTP_PASSWORD"))
        manual_allowed = mode == "manual" and auth_email_manual_mode_allowed()
        if configured:
            # Provider integration is intentionally not implemented in this slice.
            status = "BLOCKED"
            blocked_reason = "smtp_provider_not_implemented"
        elif manual_allowed:
            status = "MANUAL_COPY_READY"
            blocked_reason = None
        else:
            status = "BLOCKED"
            blocked_reason = "email_delivery_not_configured"
        row = models.AuthEmailDeliveryEvent(
            organization_id=to_uuid(organization_id) if organization_id else None,
            user_id=to_uuid(user_id) if user_id else None,
            invite_id=to_uuid(invite_id) if invite_id else None,
            token_id=to_uuid(token_id) if token_id else None,
            recipient_email=recipient_email,
            template_type=template_type,
            subject=subject,
            body_preview=body_preview,
            delivery_mode=mode,
            status=status,
            blocked_reason=blocked_reason,
            metadata_json={"raw_token_stored": False, "live_email_sent": False},
        )
        self.db.add(row)
        self.db.flush()
        return AuthEmailResult(
            event=self._public_event(row),
            delivery_configured=False,
            manual_token_available=manual_allowed,
            blocked_reason=blocked_reason,
        )

    def _public_event(self, row: models.AuthEmailDeliveryEvent) -> dict[str, Any]:
        data = model_to_dict(row)
        return data
