from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import core as models
from app.repositories.base import to_uuid


LOGIN_FAILED_LIMIT = 5
LOGIN_WINDOW_SECONDS = 15 * 60
LOGIN_COOLDOWN_SECONDS = 15 * 60
ACCOUNT_LOCK_FAILED_LIMIT = 10
PASSWORD_RESET_EMAIL_LIMIT = 3
PASSWORD_RESET_IP_LIMIT = 10
PASSWORD_RESET_WINDOW_SECONDS = 60 * 60
PASSWORD_RESET_COOLDOWN_SECONDS = 60 * 60


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    blocked_until: datetime | None = None
    reason: str | None = None
    count: int = 0


def hash_ip(ip_address: str | None) -> str | None:
    return _hash(ip_address)


def hash_device_fingerprint(device_fingerprint: str | None) -> str | None:
    return _hash(device_fingerprint)


def _hash(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class AuthRateLimitService:
    """DB-backed auth abuse limiter for pilot environments.

    This avoids Redis/runtime dependency for the friendly-pilot phase. The
    event table is also useful for monitoring failed-login and reset pressure.
    """

    def __init__(self, db: Session):
        self.db = db

    def check_login_allowed(self, *, email: str, ip_address: str | None, organization_id: str | None = None) -> RateLimitDecision:
        email_normalized = self._email(email)
        ip_hash = hash_ip(ip_address)
        blocked = self._active_block(event_type="LOGIN_BLOCKED", email=email_normalized, ip_hash=ip_hash)
        if blocked:
            return RateLimitDecision(False, blocked.blocked_until, "login_rate_limited", int(blocked.count or 0))
        cutoff = self._now() - timedelta(seconds=LOGIN_WINDOW_SECONDS)
        count = self._count_events(event_type="LOGIN_ATTEMPT", email=email_normalized, ip_hash=ip_hash, since=cutoff)
        if count >= LOGIN_FAILED_LIMIT:
            blocked_until = self._now() + timedelta(seconds=LOGIN_COOLDOWN_SECONDS)
            self.record_login_block(email=email_normalized, ip_address=ip_address, organization_id=organization_id, count=count, blocked_until=blocked_until)
            return RateLimitDecision(False, blocked_until, "login_rate_limited", count)
        return RateLimitDecision(True, count=count)

    def record_login_attempt(
        self,
        *,
        email: str,
        ip_address: str | None,
        device_fingerprint: str | None = None,
        organization_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, object]:
        return self._record(
            event_type="LOGIN_ATTEMPT",
            email=self._email(email),
            ip_address=ip_address,
            device_fingerprint=device_fingerprint,
            organization_id=organization_id,
            user_id=user_id,
        )

    def record_login_block(
        self,
        *,
        email: str,
        ip_address: str | None,
        organization_id: str | None = None,
        user_id: str | None = None,
        count: int = 0,
        blocked_until: datetime | None = None,
    ) -> dict[str, object]:
        return self._record(
            event_type="LOGIN_BLOCKED",
            email=self._email(email),
            ip_address=ip_address,
            organization_id=organization_id,
            user_id=user_id,
            count=count or LOGIN_FAILED_LIMIT,
            blocked_until=blocked_until or (self._now() + timedelta(seconds=LOGIN_COOLDOWN_SECONDS)),
        )

    def check_password_reset_allowed(self, *, email: str, ip_address: str | None) -> RateLimitDecision:
        email_normalized = self._email(email)
        ip_hash = hash_ip(ip_address)
        blocked = self._active_block(event_type="PASSWORD_RESET_BLOCKED", email=email_normalized, ip_hash=ip_hash)
        if blocked:
            return RateLimitDecision(False, blocked.blocked_until, "password_reset_rate_limited", int(blocked.count or 0))
        cutoff = self._now() - timedelta(seconds=PASSWORD_RESET_WINDOW_SECONDS)
        email_count = self._count_events(event_type="PASSWORD_RESET_REQUEST", email=email_normalized, since=cutoff)
        ip_count = self._count_events(event_type="PASSWORD_RESET_REQUEST", ip_hash=ip_hash, since=cutoff) if ip_hash else 0
        if email_count >= PASSWORD_RESET_EMAIL_LIMIT or ip_count >= PASSWORD_RESET_IP_LIMIT:
            count = max(email_count, ip_count)
            blocked_until = self._now() + timedelta(seconds=PASSWORD_RESET_COOLDOWN_SECONDS)
            self._record(
                event_type="PASSWORD_RESET_BLOCKED",
                email=email_normalized,
                ip_address=ip_address,
                count=count,
                blocked_until=blocked_until,
            )
            return RateLimitDecision(False, blocked_until, "password_reset_rate_limited", count)
        return RateLimitDecision(True, count=max(email_count, ip_count))

    def record_password_reset_request(
        self,
        *,
        email: str,
        ip_address: str | None,
        device_fingerprint: str | None = None,
        organization_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, object]:
        return self._record(
            event_type="PASSWORD_RESET_REQUEST",
            email=self._email(email),
            ip_address=ip_address,
            device_fingerprint=device_fingerprint,
            organization_id=organization_id,
            user_id=user_id,
        )

    def _record(
        self,
        *,
        event_type: str,
        email: str | None,
        ip_address: str | None,
        device_fingerprint: str | None = None,
        organization_id: str | None = None,
        user_id: str | None = None,
        count: int | None = None,
        blocked_until: datetime | None = None,
    ) -> dict[str, object]:
        window_key = self._window_key(event_type)
        row = models.AuthRateLimitEvent(
            organization_id=to_uuid(organization_id) if organization_id else None,
            user_id=to_uuid(user_id) if user_id else None,
            email=email,
            ip_hash=hash_ip(ip_address),
            device_fingerprint_hash=hash_device_fingerprint(device_fingerprint),
            event_type=event_type,
            window_key=window_key,
            count=count or 1,
            blocked_until=blocked_until,
        )
        self.db.add(row)
        self.db.flush()
        return {
            "id": str(row.id),
            "event_type": row.event_type,
            "email": row.email,
            "count": row.count,
            "blocked_until": row.blocked_until.isoformat() if row.blocked_until else None,
            "window_key": row.window_key,
        }

    def _active_block(self, *, event_type: str, email: str | None, ip_hash: str | None) -> models.AuthRateLimitEvent | None:
        now = self._now()
        filters = [models.AuthRateLimitEvent.event_type == event_type, models.AuthRateLimitEvent.blocked_until > now]
        if email and ip_hash:
            filters.append((models.AuthRateLimitEvent.email == email) | (models.AuthRateLimitEvent.ip_hash == ip_hash))
        elif email:
            filters.append(models.AuthRateLimitEvent.email == email)
        elif ip_hash:
            filters.append(models.AuthRateLimitEvent.ip_hash == ip_hash)
        else:
            return None
        return self.db.scalars(select(models.AuthRateLimitEvent).where(*filters).order_by(models.AuthRateLimitEvent.blocked_until.desc())).first()

    def _count_events(self, *, event_type: str, since: datetime, email: str | None = None, ip_hash: str | None = None) -> int:
        filters = [models.AuthRateLimitEvent.event_type == event_type, models.AuthRateLimitEvent.created_at >= since]
        if email and ip_hash:
            filters.append((models.AuthRateLimitEvent.email == email) & (models.AuthRateLimitEvent.ip_hash == ip_hash))
        elif email:
            filters.append(models.AuthRateLimitEvent.email == email)
        elif ip_hash:
            filters.append(models.AuthRateLimitEvent.ip_hash == ip_hash)
        else:
            return 0
        return int(self.db.scalar(select(func.count(models.AuthRateLimitEvent.id)).where(*filters)) or 0)

    def _window_key(self, event_type: str) -> str:
        seconds = LOGIN_WINDOW_SECONDS if event_type.startswith("LOGIN") else PASSWORD_RESET_WINDOW_SECONDS
        bucket = int(self._now().timestamp() // seconds)
        return f"{event_type}:{bucket}"

    def _email(self, email: str | None) -> str | None:
        value = str(email or "").strip().lower()
        return value or None

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)
