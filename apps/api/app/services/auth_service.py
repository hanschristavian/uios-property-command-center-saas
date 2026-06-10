from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import BRANCH_ADMIN_ROLES, ROLE_PERMISSIONS, SUPER_ADMIN_ROLES
from app.db.models import core as models
from app.repositories.audit_logs_repository import AuditLogsRepository
from app.repositories.base import model_to_dict, to_uuid


SESSION_COOKIE_NAME = "uios_session"
SESSION_TTL_SECONDS = 60 * 60 * 12
LOCAL_APP_ENVS = {"local", "dev", "development", "test", "testing"}
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
PASSWORD_MIN_LENGTH = 12
PASSWORD_RESET_TTL_SECONDS = 60 * 60
INVITE_TTL_SECONDS = 60 * 60 * 24 * 7
ACCOUNT_LOCK_FAILED_LIMIT = 10
ACCOUNT_LOCK_SECONDS = 15 * 60
MFA_CHALLENGE_TTL_SECONDS = 5 * 60
TOTP_PERIOD_SECONDS = 30
TOTP_DIGITS = 6

_password_hasher = PasswordHasher()


@dataclass(frozen=True)
class AuthPrincipal:
    user: dict[str, Any]
    session: dict[str, Any] | None
    auth_method: str
    csrf_required: bool = False

    @property
    def organization_id(self) -> str | None:
        return self.user.get("organization_id")

    @property
    def branch_id(self) -> str | None:
        if self.session and self.session.get("branch_id"):
            return self.session.get("branch_id")
        return self.user.get("branch_id")

    @property
    def user_id(self) -> str:
        return self.user["id"]

    @property
    def role_name(self) -> str:
        return self.user.get("role_name") or "AGENT"


def current_app_env() -> str:
    return os.getenv("APP_ENV", settings.app_env).lower()


def dev_header_auth_allowed() -> bool:
    return settings.dev_auth_enabled and current_app_env() in LOCAL_APP_ENVS


def secure_cookie_required() -> bool:
    return current_app_env() not in LOCAL_APP_ENVS


def hash_token(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError("password_too_short")
    weak = {password.lower()} & {"password123456", "password123!", "changeme1234", "qwerty123456", "demo12345678"}
    if weak:
        raise ValueError("password_too_weak")
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return bool(_password_hasher.verify(password_hash, password))
    except (VerifyMismatchError, VerificationError, ValueError):
        return False


def generate_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _decode_totp_secret(secret: str) -> bytes:
    normalized = secret.strip().replace(" ", "").upper()
    padding = "=" * ((8 - len(normalized) % 8) % 8)
    return base64.b32decode(normalized + padding)


def generate_totp_code(secret: str, *, for_time: int | None = None) -> str:
    timestamp = int(for_time if for_time is not None else time.time())
    counter = timestamp // TOTP_PERIOD_SECONDS
    digest = hmac.new(_decode_totp_secret(secret), struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10**TOTP_DIGITS)).zfill(TOTP_DIGITS)


def verify_totp_code(secret: str | None, code: str | None, *, window: int = 1) -> bool:
    if not secret or not code:
        return False
    normalized = str(code).strip().replace(" ", "")
    if not normalized.isdigit() or len(normalized) != TOTP_DIGITS:
        return False
    now = int(time.time())
    for step in range(-window, window + 1):
        if hmac.compare_digest(generate_totp_code(secret, for_time=now + (step * TOTP_PERIOD_SECONDS)), normalized):
            return True
    return False


def normalize_recovery_code(code: str | None) -> str:
    return str(code or "").strip().replace(" ", "").upper()


class AuthService:
    """Production-auth foundation for cookie sessions and RBAC.

    Dev headers remain available only in local/dev/test mode. Production-mode
    route protection should use cookie sessions validated by this service.
    """

    def __init__(self, db: Session):
        self.db = db

    def create_user_with_password(self, payload: dict[str, Any], *, actor_id: str | None = None) -> dict[str, Any]:
        organization_id = to_uuid(payload.get("organization_id"))
        if organization_id is None:
            raise ValueError("organization_id_required")
        email = str(payload.get("email") or "").strip().lower()
        if not email:
            raise ValueError("email_required")
        password = payload.get("password")
        if not isinstance(password, str):
            raise ValueError("password_required")
        now = datetime.now(timezone.utc)
        row = self.db.scalars(select(models.User).where(models.User.email == email)).first()
        if row is None:
            user_data = {
                "organization_id": organization_id,
                "branch_id": to_uuid(payload.get("branch_id")) if payload.get("branch_id") else None,
                "email": email,
                "full_name": payload.get("full_name") or email,
                "role_name": payload.get("role_name") or "AGENT",
                "status": "ACTIVE",
                "auth_status": "ACTIVE",
                "created_by": to_uuid(actor_id) if actor_id else None,
                "updated_by": to_uuid(actor_id) if actor_id else None,
            }
            if payload.get("id"):
                user_data["id"] = to_uuid(payload.get("id"))
            row = models.User(**user_data)
            self.db.add(row)
        elif str(row.organization_id) != str(organization_id):
            raise ValueError("email_belongs_to_different_tenant")
        row.password_hash = hash_password(password)
        row.password_set_at = now
        row.auth_status = payload.get("auth_status") or "ACTIVE"
        row.status = payload.get("status") or row.status or "ACTIVE"
        row.failed_login_count = 0
        row.locked_until = None
        row.updated_by = to_uuid(actor_id) if actor_id else row.updated_by
        self.db.flush()
        result = self._public_user(row)
        AuditLogsRepository(self.db).create_event(
            str(organization_id),
            actor_id=actor_id,
            action="auth.user_password_set",
            entity_type="user",
            entity_id=result["id"],
            after=result | {"password_hash_stored": True},
        )
        return result

    def authenticate_email_password(
        self,
        *,
        email: str,
        password: str,
        organization_id: str | None = None,
        branch_id: str | None = None,
        device_fingerprint: str | None = None,
        user_agent: str | None = None,
        ip_address: str | None = None,
        defer_mfa: bool = False,
    ) -> dict[str, Any]:
        email_normalized = email.strip().lower()
        stmt = select(models.User).where(models.User.email == email_normalized)
        if organization_id:
            stmt = stmt.where(models.User.organization_id == to_uuid(organization_id))
        user = self.db.scalars(stmt).first()
        if user is None:
            self._login_event(None, branch_id, None, email_normalized, "LOGIN_FAILED", "user_not_found", device_fingerprint, user_agent, ip_address)
            raise ValueError("invalid_credentials")
        if not self._user_can_authenticate(user):
            self._login_event(str(user.organization_id) if user.organization_id else None, str(user.branch_id) if user.branch_id else branch_id, str(user.id), user.email, "LOGIN_FAILED", "user_not_active", device_fingerprint, user_agent, ip_address)
            raise PermissionError("user_not_active")
        if user.locked_until and self._as_aware(user.locked_until) > datetime.now(timezone.utc):
            self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else branch_id, str(user.id), user.email, "LOGIN_FAILED", "user_locked", device_fingerprint, user_agent, ip_address)
            raise PermissionError("user_locked")
        if not verify_password(password, user.password_hash):
            user.failed_login_count = int(user.failed_login_count or 0) + 1
            if user.failed_login_count >= ACCOUNT_LOCK_FAILED_LIMIT:
                user.locked_until = datetime.now(timezone.utc) + timedelta(seconds=ACCOUNT_LOCK_SECONDS)
            self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else branch_id, str(user.id), user.email, "LOGIN_FAILED", "invalid_credentials", device_fingerprint, user_agent, ip_address)
            self.db.flush()
            raise ValueError("invalid_credentials")
        user.failed_login_count = 0
        user.locked_until = None
        user.last_login_at = datetime.now(timezone.utc)
        self.db.flush()
        if defer_mfa and self._mfa_login_required(user):
            challenge = self.create_mfa_login_challenge(
                user=user,
                branch_id=branch_id or (str(user.branch_id) if user.branch_id else None),
                device_fingerprint=device_fingerprint,
                user_agent=user_agent,
                ip_address=ip_address,
            )
            return {
                "mfa_required": True,
                "mfa_challenge_token": challenge["token"],
                "mfa_challenge": challenge["challenge"],
                "user": self._public_user(user),
                "display_once_only": True,
            }
        return self.issue_session(
            organization_id=str(user.organization_id) if user.organization_id else None,
            user_id=str(user.id),
            branch_id=branch_id or (str(user.branch_id) if user.branch_id else None),
            email=user.email,
            device_fingerprint=device_fingerprint,
            user_agent=user_agent,
            ip_address=ip_address,
            auth_method="PASSWORD",
        )

    def create_mfa_login_challenge(
        self,
        *,
        user: models.User,
        branch_id: str | None,
        device_fingerprint: str | None,
        user_agent: str | None,
        ip_address: str | None,
    ) -> dict[str, Any]:
        token = secrets.token_urlsafe(32)
        row = models.AuthPasswordResetToken(
            organization_id=user.organization_id,
            user_id=user.id,
            token_hash=hash_token(token) or "",
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=MFA_CHALLENGE_TTL_SECONDS),
            purpose="MFA_LOGIN",
            ip_hash=hash_token(ip_address),
            device_fingerprint_hash=hash_token(device_fingerprint),
            status="ACTIVE",
        )
        self.db.add(row)
        self.db.flush()
        self._login_event(
            str(user.organization_id) if user.organization_id else None,
            branch_id,
            str(user.id),
            user.email,
            "MFA_CHALLENGE_CREATED",
            "totp_required",
            device_fingerprint,
            user_agent,
            ip_address,
        )
        return {"token": token, "challenge": self._public_reset_token(row)}

    def verify_mfa_login(
        self,
        *,
        challenge_token: str,
        code: str | None = None,
        recovery_code: str | None = None,
        branch_id: str | None = None,
        device_fingerprint: str | None = None,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        row = self.db.scalars(
            select(models.AuthPasswordResetToken).where(
                models.AuthPasswordResetToken.token_hash == hash_token(challenge_token),
                models.AuthPasswordResetToken.status == "ACTIVE",
                models.AuthPasswordResetToken.purpose == "MFA_LOGIN",
            )
        ).first()
        now = datetime.now(timezone.utc)
        if row is None:
            raise PermissionError("mfa_challenge_invalid")
        if self._as_aware(row.expires_at) <= now:
            row.status = "EXPIRED"
            self.db.flush()
            raise PermissionError("mfa_challenge_expired")
        user = self.db.get(models.User, row.user_id)
        if user is None or not self._user_can_authenticate(user):
            row.status = "REVOKED"
            self.db.flush()
            raise PermissionError("user_not_active")
        verified_by = None
        if verify_totp_code(user.mfa_totp_secret, code):
            verified_by = "totp"
        elif recovery_code and self._consume_recovery_code(user, recovery_code):
            verified_by = "recovery_code"
        if verified_by is None:
            self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else branch_id, str(user.id), user.email, "MFA_LOGIN_FAILED", "invalid_mfa_code", device_fingerprint, user_agent, ip_address)
            self.db.flush()
            raise PermissionError("mfa_code_invalid")
        row.status = "USED"
        row.used_at = now
        user.mfa_last_verified_at = now
        self.db.flush()
        result = self.issue_session(
            organization_id=str(user.organization_id) if user.organization_id else None,
            user_id=str(user.id),
            branch_id=branch_id or (str(user.branch_id) if user.branch_id else None),
            email=user.email,
            device_fingerprint=device_fingerprint,
            user_agent=user_agent,
            ip_address=ip_address,
            auth_method="PASSWORD_MFA",
        )
        self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else branch_id, str(user.id), user.email, "MFA_LOGIN_SUCCESS", verified_by, device_fingerprint, user_agent, ip_address)
        return result

    def issue_session(
        self,
        *,
        organization_id: str | None,
        user_id: str,
        branch_id: str | None,
        email: str | None,
        device_fingerprint: str | None = None,
        user_agent: str | None = None,
        ip_address: str | None = None,
        auth_method: str = "PASSWORD",
        single_active_session: bool = True,
    ) -> dict[str, Any]:
        user = self.db.scalars(select(models.User).where(models.User.id == to_uuid(user_id))).first()
        if user is None:
            self._login_event(organization_id, branch_id, None, email, "LOGIN_FAILED", "user_not_found", device_fingerprint, user_agent, ip_address)
            raise ValueError("user_not_found")
        if not self._user_can_authenticate(user):
            self._login_event(organization_id, branch_id or (str(user.branch_id) if user.branch_id else None), user_id, email or user.email, "LOGIN_FAILED", "user_not_active", device_fingerprint, user_agent, ip_address)
            raise PermissionError("user_not_active")
        if single_active_session:
            self.revoke_sessions_for_user(str(user.organization_id) if user.organization_id else organization_id, user_id, reason="new_login_single_active_session")
        session_token = secrets.token_urlsafe(32)
        csrf_token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=SESSION_TTL_SECONDS)
        row = models.UserSession(
            organization_id=to_uuid(organization_id) if organization_id else user.organization_id,
            branch_id=to_uuid(branch_id) if branch_id else user.branch_id,
            user_id=user.id,
            session_token_hash=hash_token(session_token) or "",
            csrf_token_hash=hash_token(csrf_token),
            device_fingerprint_hash=hash_token(device_fingerprint),
            user_agent=user_agent,
            ip_hash=hash_token(ip_address),
            status="ACTIVE",
            expires_at=expires_at,
            auth_method=auth_method,
            session_version=1,
            created_at=now,
            last_seen_at=now,
        )
        self.db.add(row)
        self.db.flush()
        self._login_event(str(row.organization_id) if row.organization_id else None, str(row.branch_id) if row.branch_id else None, str(user.id), email or user.email, "LOGIN_SUCCESS", None, device_fingerprint, user_agent, ip_address)
        return {
            "user": self._public_user(user),
            "session": model_to_dict(row),
            "session_token": session_token,
            "csrf_token": csrf_token,
            "cookie_name": SESSION_COOKIE_NAME,
            "max_age": SESSION_TTL_SECONDS,
        }

    def validate_session(self, session_token: str | None) -> AuthPrincipal:
        if not session_token:
            raise PermissionError("session_required")
        row = self.db.scalars(
            select(models.UserSession).where(
                models.UserSession.session_token_hash == hash_token(session_token),
                models.UserSession.status == "ACTIVE",
            )
        ).first()
        if row is None:
            raise PermissionError("session_invalid")
        now = datetime.now(timezone.utc)
        if row.expires_at and self._as_aware(row.expires_at) <= now:
            row.status = "EXPIRED"
            row.revoked_at = now
            row.revoke_reason = "session_expired"
            self._login_event(str(row.organization_id) if row.organization_id else None, str(row.branch_id) if row.branch_id else None, str(row.user_id), None, "SESSION_EXPIRED", "session_expired", None, row.user_agent, None)
            self.db.flush()
            raise PermissionError("session_expired")
        user = self.db.get(models.User, row.user_id)
        if user is None or not self._user_can_authenticate(user):
            raise PermissionError("user_not_active")
        if user.locked_until and self._as_aware(user.locked_until) > now:
            raise PermissionError("user_locked")
        row.last_seen_at = now
        self.db.flush()
        return AuthPrincipal(user=self._public_user(user), session=model_to_dict(row), auth_method=row.auth_method, csrf_required=True)

    def revoke_session(self, session_token: str | None, *, reason: str = "logout") -> dict[str, Any]:
        if not session_token:
            raise PermissionError("session_required")
        row = self.db.scalars(select(models.UserSession).where(models.UserSession.session_token_hash == hash_token(session_token))).first()
        if row is None:
            raise PermissionError("session_invalid")
        before = model_to_dict(row)
        row.status = "REVOKED"
        row.revoked_at = datetime.now(timezone.utc)
        row.revoke_reason = reason
        self.db.flush()
        self._login_event(str(row.organization_id) if row.organization_id else None, str(row.branch_id) if row.branch_id else None, str(row.user_id), None, "SESSION_REVOKED", reason, None, row.user_agent, None)
        return {"before": before, "after": model_to_dict(row)}

    def revoke_sessions_for_user(self, organization_id: str | None, user_id: str, *, reason: str) -> int:
        stmt = select(models.UserSession).where(models.UserSession.user_id == to_uuid(user_id), models.UserSession.status == "ACTIVE")
        if organization_id:
            stmt = stmt.where(models.UserSession.organization_id == to_uuid(organization_id))
        rows = self.db.scalars(stmt).all()
        now = datetime.now(timezone.utc)
        for row in rows:
            row.status = "REVOKED"
            row.revoked_at = now
            row.revoke_reason = reason
            self._login_event(str(row.organization_id) if row.organization_id else None, str(row.branch_id) if row.branch_id else None, str(row.user_id), None, "SESSION_REVOKED", reason, None, row.user_agent, None)
        self.db.flush()
        return len(rows)

    def create_csrf_token(self, session_token: str | None) -> str:
        principal = self.validate_session(session_token)
        if not principal.session:
            raise PermissionError("session_required")
        row = self.db.get(models.UserSession, to_uuid(principal.session["id"]))
        if row is None:
            raise PermissionError("session_invalid")
        token = secrets.token_urlsafe(32)
        row.csrf_token_hash = hash_token(token)
        self.db.flush()
        return token

    def verify_csrf_token(self, principal: AuthPrincipal, token: str | None) -> bool:
        if not principal.session:
            return False
        expected = principal.session.get("csrf_token_hash")
        if not expected or not token:
            return False
        return hmac.compare_digest(str(expected), str(hash_token(token)))

    def create_password_reset_token(
        self,
        *,
        user: models.User,
        purpose: str = "PASSWORD_RESET",
        requested_by: str | None = None,
        ip_address: str | None = None,
        device_fingerprint: str | None = None,
    ) -> dict[str, Any]:
        token = secrets.token_urlsafe(32)
        row = models.AuthPasswordResetToken(
            organization_id=user.organization_id,
            user_id=user.id,
            token_hash=hash_token(token) or "",
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=PASSWORD_RESET_TTL_SECONDS),
            purpose=purpose,
            requested_by=to_uuid(requested_by) if requested_by else None,
            ip_hash=hash_token(ip_address),
            device_fingerprint_hash=hash_token(device_fingerprint),
            status="ACTIVE",
        )
        self.db.add(row)
        self.db.flush()
        self._login_event(
            str(user.organization_id) if user.organization_id else None,
            str(user.branch_id) if user.branch_id else None,
            str(user.id),
            user.email,
            "PASSWORD_RESET_REQUEST",
            purpose.lower(),
            device_fingerprint,
            None,
            ip_address,
        )
        return {"token": token, "token_record": self._public_reset_token(row), "display_once_only": True}

    def confirm_password_reset(self, *, token: str, new_password: str) -> dict[str, Any]:
        row = self.db.scalars(
            select(models.AuthPasswordResetToken).where(
                models.AuthPasswordResetToken.token_hash == hash_token(token),
                models.AuthPasswordResetToken.status == "ACTIVE",
            )
        ).first()
        now = datetime.now(timezone.utc)
        if row is None:
            raise PermissionError("password_reset_token_invalid")
        if self._as_aware(row.expires_at) <= now:
            row.status = "EXPIRED"
            self.db.flush()
            raise PermissionError("password_reset_token_expired")
        user = self.db.get(models.User, row.user_id)
        if user is None:
            row.status = "REVOKED"
            self.db.flush()
            raise PermissionError("password_reset_user_not_found")
        user.password_hash = hash_password(new_password)
        user.password_set_at = now
        user.failed_login_count = 0
        user.locked_until = None
        user.auth_status = "ACTIVE"
        user.status = "ACTIVE"
        row.status = "USED"
        row.used_at = now
        revoked = self.revoke_sessions_for_user(str(user.organization_id) if user.organization_id else None, str(user.id), reason="password_reset")
        self._login_event(str(user.organization_id) if user.organization_id else None, str(user.branch_id) if user.branch_id else None, str(user.id), user.email, "PASSWORD_RESET_CONFIRMED", row.purpose.lower(), None, None, None)
        AuditLogsRepository(self.db).create_event(
            str(user.organization_id),
            actor_id=str(user.id),
            action="auth.password_reset_confirmed",
            entity_type="user",
            entity_id=str(user.id),
            after={"user_id": str(user.id), "revoked_sessions": revoked, "password_hash_stored": True},
        )
        self.db.flush()
        return {"user": self._public_user(user), "revoked_sessions": revoked, "token": self._public_reset_token(row)}

    def create_invite(
        self,
        *,
        organization_id: str,
        branch_id: str | None,
        email: str,
        role_name: str,
        invited_by: str | None,
        ttl_seconds: int = INVITE_TTL_SECONDS,
    ) -> dict[str, Any]:
        token = secrets.token_urlsafe(32)
        row = models.UserInvite(
            organization_id=to_uuid(organization_id),
            branch_id=to_uuid(branch_id) if branch_id else None,
            email=email.strip().lower(),
            role_name=role_name,
            invited_by=to_uuid(invited_by) if invited_by else None,
            token_hash=hash_token(token) or "",
            status="PENDING",
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds),
        )
        self.db.add(row)
        self.db.flush()
        result = self._public_invite(row)
        AuditLogsRepository(self.db).create_event(
            organization_id,
            actor_id=invited_by,
            action="user_invite.created",
            entity_type="user_invite",
            entity_id=result["id"],
            after=result | {"manual_copy_token": True},
        )
        return {"invite": result, "token": token, "display_once_only": True}

    def list_invites(self, *, organization_id: str, branch_id: str | None = None) -> list[dict[str, Any]]:
        stmt = select(models.UserInvite).where(models.UserInvite.organization_id == to_uuid(organization_id)).order_by(models.UserInvite.created_at.desc())
        if branch_id:
            stmt = stmt.where(models.UserInvite.branch_id == to_uuid(branch_id))
        return [self._public_invite(row) for row in self.db.scalars(stmt).all()]

    def revoke_invite(self, *, organization_id: str, invite_id: str, branch_id: str | None, actor_id: str | None) -> dict[str, Any]:
        stmt = select(models.UserInvite).where(models.UserInvite.organization_id == to_uuid(organization_id), models.UserInvite.id == to_uuid(invite_id))
        if branch_id:
            stmt = stmt.where(models.UserInvite.branch_id == to_uuid(branch_id))
        row = self.db.scalars(stmt).first()
        if row is None:
            raise ValueError("invite_not_found")
        if row.status != "PENDING":
            raise ValueError("invite_not_pending")
        before = self._public_invite(row)
        row.status = "REVOKED"
        self.db.flush()
        result = self._public_invite(row)
        AuditLogsRepository(self.db).create_event(
            organization_id,
            actor_id=actor_id,
            action="user_invite.revoked",
            entity_type="user_invite",
            entity_id=result["id"],
            before=before,
            after=result,
        )
        return result

    def accept_invite(self, *, token: str, password: str, full_name: str | None = None) -> dict[str, Any]:
        row = self.db.scalars(
            select(models.UserInvite).where(
                models.UserInvite.token_hash == hash_token(token),
                models.UserInvite.status == "PENDING",
            )
        ).first()
        now = datetime.now(timezone.utc)
        if row is None:
            raise PermissionError("invite_token_invalid")
        if self._as_aware(row.expires_at) <= now:
            row.status = "EXPIRED"
            self.db.flush()
            raise PermissionError("invite_token_expired")
        existing = self.db.scalars(select(models.User).where(models.User.email == row.email)).first()
        if existing is not None and str(existing.organization_id) != str(row.organization_id):
            raise PermissionError("invite_email_tenant_conflict")
        user = existing
        if user is None:
            user = models.User(
                organization_id=row.organization_id,
                branch_id=row.branch_id,
                email=row.email,
                full_name=full_name or row.email,
                role_name=row.role_name,
                status="ACTIVE",
                auth_status="ACTIVE",
                created_by=row.invited_by,
                updated_by=row.invited_by,
            )
            self.db.add(user)
        user.branch_id = row.branch_id
        user.role_name = row.role_name
        user.full_name = full_name or user.full_name or row.email
        user.password_hash = hash_password(password)
        user.password_set_at = now
        user.failed_login_count = 0
        user.locked_until = None
        user.status = "ACTIVE"
        user.auth_status = "ACTIVE"
        row.status = "ACCEPTED"
        row.accepted_at = now
        self.db.flush()
        result = {"invite": self._public_invite(row), "user": self._public_user(user)}
        AuditLogsRepository(self.db).create_event(
            str(row.organization_id),
            actor_id=str(user.id),
            action="user_invite.accepted",
            entity_type="user_invite",
            entity_id=str(row.id),
            after=result,
        )
        self._login_event(str(row.organization_id), str(row.branch_id) if row.branch_id else None, str(user.id), user.email, "INVITE_ACCEPTED", None, None, None, None)
        return result

    def get_mfa_status(self, principal: AuthPrincipal) -> dict[str, Any]:
        user = self.db.get(models.User, to_uuid(principal.user_id))
        if user is None:
            raise PermissionError("user_not_found")
        active_recovery_codes = self.db.scalars(
            select(models.AuthMfaRecoveryCode).where(
                models.AuthMfaRecoveryCode.user_id == user.id,
                models.AuthMfaRecoveryCode.status == "ACTIVE",
            )
        ).all()
        return {
            "status": user.mfa_status or "DISABLED",
            "required": bool(user.mfa_required),
            "enabled_at": user.mfa_enabled_at.isoformat() if user.mfa_enabled_at else None,
            "last_verified_at": user.mfa_last_verified_at.isoformat() if user.mfa_last_verified_at else None,
            "recovery_codes_remaining": len(active_recovery_codes),
        }

    def start_mfa_setup(self, principal: AuthPrincipal) -> dict[str, Any]:
        user = self.db.get(models.User, to_uuid(principal.user_id))
        if user is None:
            raise PermissionError("user_not_found")
        secret = generate_totp_secret()
        user.mfa_totp_secret = secret
        user.mfa_status = "PENDING"
        self.db.flush()
        issuer = "UIOS Property Command Center"
        label = f"{issuer}:{user.email}"
        otpauth_uri = f"otpauth://totp/{label}?secret={secret}&issuer={issuer.replace(' ', '%20')}&digits={TOTP_DIGITS}&period={TOTP_PERIOD_SECONDS}"
        AuditLogsRepository(self.db).create_event(
            str(user.organization_id),
            actor_id=str(user.id),
            action="auth.mfa_setup_started",
            entity_type="user",
            entity_id=str(user.id),
            after={"user_id": str(user.id), "mfa_status": user.mfa_status, "secret_display_once": True},
        )
        self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else None, str(user.id), user.email, "MFA_SETUP_STARTED", None, None, None, None)
        return {
            "status": user.mfa_status,
            "secret": secret,
            "otpauth_uri": otpauth_uri,
            "display_once_only": True,
        }

    def confirm_mfa_setup(self, principal: AuthPrincipal, *, code: str) -> dict[str, Any]:
        user = self.db.get(models.User, to_uuid(principal.user_id))
        if user is None:
            raise PermissionError("user_not_found")
        if not user.mfa_totp_secret:
            raise PermissionError("mfa_setup_not_started")
        if not verify_totp_code(user.mfa_totp_secret, code):
            self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else None, str(user.id), user.email, "MFA_SETUP_FAILED", "invalid_totp_code", None, None, None)
            self.db.flush()
            raise PermissionError("mfa_code_invalid")
        now = datetime.now(timezone.utc)
        self._revoke_recovery_codes(user)
        recovery_codes = self._create_recovery_codes(user)
        user.mfa_status = "ENABLED"
        user.mfa_enabled_at = now
        user.mfa_last_verified_at = now
        self.db.flush()
        AuditLogsRepository(self.db).create_event(
            str(user.organization_id),
            actor_id=str(user.id),
            action="auth.mfa_enabled",
            entity_type="user",
            entity_id=str(user.id),
            after={"user_id": str(user.id), "mfa_status": user.mfa_status, "recovery_codes_created": len(recovery_codes)},
        )
        self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else None, str(user.id), user.email, "MFA_SETUP_CONFIRMED", None, None, None, None)
        return {"status": user.mfa_status, "recovery_codes": recovery_codes, "display_once_only": True}

    def disable_mfa(self, principal: AuthPrincipal, *, code: str | None = None, recovery_code: str | None = None) -> dict[str, Any]:
        user = self.db.get(models.User, to_uuid(principal.user_id))
        if user is None:
            raise PermissionError("user_not_found")
        if (user.mfa_status or "DISABLED") != "ENABLED":
            raise PermissionError("mfa_not_enabled")
        valid = verify_totp_code(user.mfa_totp_secret, code)
        if not valid and recovery_code:
            valid = self._consume_recovery_code(user, recovery_code)
        if not valid:
            self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else None, str(user.id), user.email, "MFA_DISABLE_FAILED", "invalid_mfa_code", None, None, None)
            self.db.flush()
            raise PermissionError("mfa_code_invalid")
        user.mfa_status = "DISABLED"
        user.mfa_totp_secret = None
        user.mfa_required = False
        user.mfa_last_verified_at = datetime.now(timezone.utc)
        self._revoke_recovery_codes(user)
        self.db.flush()
        AuditLogsRepository(self.db).create_event(
            str(user.organization_id),
            actor_id=str(user.id),
            action="auth.mfa_disabled",
            entity_type="user",
            entity_id=str(user.id),
            after={"user_id": str(user.id), "mfa_status": user.mfa_status},
        )
        self._login_event(str(user.organization_id), str(user.branch_id) if user.branch_id else None, str(user.id), user.email, "MFA_DISABLED", None, None, None, None)
        return {"status": user.mfa_status}

    def require_user_context(self, principal: AuthPrincipal) -> AuthPrincipal:
        if not principal.user_id:
            raise PermissionError("user_context_required")
        return principal

    def require_platform_admin_context(self, principal: AuthPrincipal) -> AuthPrincipal:
        if principal.role_name not in SUPER_ADMIN_ROLES:
            raise PermissionError("platform_admin_required")
        return principal

    def require_branch_permission(self, principal: AuthPrincipal, branch_id: str | None, permission: str = "branch:admin") -> AuthPrincipal:
        if principal.role_name in {"SUPER_ADMIN", "SUPPORT_ADMIN"}:
            return principal
        if not self._has_permission(principal.role_name, permission):
            raise PermissionError("permission_denied")
        if branch_id and principal.branch_id and str(principal.branch_id) != str(branch_id) and principal.role_name != "HQ_ADMIN":
            raise PermissionError("cross_branch_access_blocked")
        return principal

    def require_org_permission(self, principal: AuthPrincipal, organization_id: str | None, permission: str = "tenant:read") -> AuthPrincipal:
        if principal.role_name in SUPER_ADMIN_ROLES:
            return principal
        if organization_id and principal.organization_id and str(principal.organization_id) != str(organization_id):
            raise PermissionError("cross_tenant_access_blocked")
        if not self._has_permission(principal.role_name, permission):
            raise PermissionError("permission_denied")
        return principal

    def require_agent_seat_active(self, principal: AuthPrincipal) -> AuthPrincipal:
        if principal.role_name not in {"AGENT"}:
            return principal
        if not principal.organization_id or not principal.branch_id:
            raise PermissionError("agent_seat_required")
        row = self.db.scalars(
            select(models.AgentSeatAssignment).where(
                models.AgentSeatAssignment.organization_id == to_uuid(principal.organization_id),
                models.AgentSeatAssignment.branch_id == to_uuid(principal.branch_id),
                models.AgentSeatAssignment.user_id == to_uuid(principal.user_id),
                models.AgentSeatAssignment.status == "ACTIVE",
            )
        ).first()
        if row is None:
            raise PermissionError("agent_seat_required")
        return principal

    def _has_permission(self, role_name: str, permission: str) -> bool:
        permissions = ROLE_PERMISSIONS.get(role_name, set())
        return "*" in permissions or permission in permissions

    def _mfa_login_required(self, user: models.User) -> bool:
        return (user.mfa_status or "DISABLED") == "ENABLED" and bool(user.mfa_totp_secret)

    def _create_recovery_codes(self, user: models.User, *, count: int = 10) -> list[str]:
        codes: list[str] = []
        for _ in range(count):
            code = f"{secrets.token_hex(3)}-{secrets.token_hex(3)}".upper()
            codes.append(code)
            self.db.add(
                models.AuthMfaRecoveryCode(
                    organization_id=user.organization_id,
                    user_id=user.id,
                    code_hash=hash_token(normalize_recovery_code(code)) or "",
                    status="ACTIVE",
                )
            )
        self.db.flush()
        return codes

    def _consume_recovery_code(self, user: models.User, code: str | None) -> bool:
        code_hash = hash_token(normalize_recovery_code(code))
        if not code_hash:
            return False
        row = self.db.scalars(
            select(models.AuthMfaRecoveryCode).where(
                models.AuthMfaRecoveryCode.organization_id == user.organization_id,
                models.AuthMfaRecoveryCode.user_id == user.id,
                models.AuthMfaRecoveryCode.code_hash == code_hash,
                models.AuthMfaRecoveryCode.status == "ACTIVE",
            )
        ).first()
        if row is None:
            return False
        row.status = "USED"
        row.used_at = datetime.now(timezone.utc)
        self.db.flush()
        return True

    def _revoke_recovery_codes(self, user: models.User) -> int:
        rows = self.db.scalars(
            select(models.AuthMfaRecoveryCode).where(
                models.AuthMfaRecoveryCode.organization_id == user.organization_id,
                models.AuthMfaRecoveryCode.user_id == user.id,
                models.AuthMfaRecoveryCode.status == "ACTIVE",
            )
        ).all()
        for row in rows:
            row.status = "REVOKED"
        self.db.flush()
        return len(rows)

    def _user_can_authenticate(self, user: models.User) -> bool:
        return user.status == "ACTIVE" and (user.auth_status or "ACTIVE") == "ACTIVE"

    def _login_event(
        self,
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
                reason=reason,
                device_fingerprint_hash=hash_token(device_fingerprint),
                user_agent=user_agent,
                ip_hash=hash_token(ip_address),
            )
        )
        self.db.flush()

    def _public_user(self, user: models.User) -> dict[str, Any]:
        data = model_to_dict(user)
        data.pop("password_hash", None)
        data.pop("mfa_totp_secret", None)
        return data

    def _public_reset_token(self, row: models.AuthPasswordResetToken) -> dict[str, Any]:
        data = model_to_dict(row)
        data.pop("token_hash", None)
        return data

    def _public_invite(self, row: models.UserInvite) -> dict[str, Any]:
        data = model_to_dict(row)
        data.pop("token_hash", None)
        return data

    def _as_aware(self, value: datetime) -> datetime:
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def branch_admin_roles() -> set[str]:
    return set(BRANCH_ADMIN_ROLES)
