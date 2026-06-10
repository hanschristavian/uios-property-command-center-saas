from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import core as models
from app.repositories.audit_logs_repository import AuditLogsRepository
from app.repositories.base import model_to_dict, to_uuid


ACTIVE_SUBSCRIPTION_STATUSES = {"TRIAL", "ACTIVE"}


class SubscriptionService:
    """Commercial seat-control service for branch-level SaaS subscriptions."""

    def __init__(self, db: Session):
        self.db = db

    def ensure_default_plans(self) -> list[dict[str, Any]]:
        plans = [
            ("BRANCH_5", "Branch 5 Agents", 5, 1),
            ("BRANCH_10", "Branch 10 Agents", 10, 1),
            ("BRANCH_20", "Branch 20 Agents", 20, 2),
            ("BRANCH_50", "Branch 50 Agents", 50, 5),
        ]
        rows: list[dict[str, Any]] = []
        for code, name, seats, branches in plans:
            existing = self.db.scalars(select(models.SubscriptionPlan).where(models.SubscriptionPlan.code == code)).first()
            if existing:
                rows.append(model_to_dict(existing))
                continue
            row = models.SubscriptionPlan(
                code=code,
                name=name,
                included_agent_seats=seats,
                max_branches=branches,
                features={"seat_tiers": [5, 10, 20, 50], "waba": "receive_only_until_manual_send_slice"},
                status="ACTIVE",
            )
            self.db.add(row)
            self.db.flush()
            rows.append(model_to_dict(row))
        return rows

    def create_subscription(self, payload: dict[str, Any], *, platform_admin_id: str | None = None) -> dict[str, Any]:
        plan_id = to_uuid(payload.get("plan_id"))
        if plan_id is None:
            plan = self.db.scalars(select(models.SubscriptionPlan).where(models.SubscriptionPlan.code == payload.get("plan_code", "BRANCH_5"))).first()
            if plan is None:
                self.ensure_default_plans()
                plan = self.db.scalars(select(models.SubscriptionPlan).where(models.SubscriptionPlan.code == payload.get("plan_code", "BRANCH_5"))).first()
            plan_id = plan.id  # type: ignore[union-attr]
        plan_row = self.db.get(models.SubscriptionPlan, plan_id)
        if plan_row is None:
            raise ValueError("subscription_plan_not_found")
        organization_id = to_uuid(payload.get("organization_id"))
        if organization_id is None:
            raise ValueError("organization_id_required")
        row = models.Subscription(
            organization_id=organization_id,
            branch_id=to_uuid(payload.get("branch_id")),
            plan_id=plan_id,
            status=payload.get("status") or "TRIAL",
            agent_seat_limit=int(payload.get("agent_seat_limit") or plan_row.included_agent_seats),
            branch_limit=int(payload.get("branch_limit") or plan_row.max_branches),
            starts_at=payload.get("starts_at") if isinstance(payload.get("starts_at"), datetime) else datetime.now(timezone.utc),
            renews_at=payload.get("renews_at"),
            metadata_json=payload.get("metadata") or {"created_by": "super_admin"},
        )
        self.db.add(row)
        self.db.flush()
        result = model_to_dict(row)
        AuditLogsRepository(self.db).create_event(
            str(organization_id),
            actor_id=None,
            action="subscription.created",
            entity_type="subscription",
            entity_id=result["id"],
            after=result | {"platform_admin_id": platform_admin_id},
        )
        return result

    def active_subscription_for_branch(self, organization_id: str, branch_id: str | None) -> dict[str, Any] | None:
        org_id = to_uuid(organization_id)
        branch_uuid = to_uuid(branch_id) if branch_id else None
        stmt = (
            select(models.Subscription)
            .where(models.Subscription.organization_id == org_id, models.Subscription.status.in_(ACTIVE_SUBSCRIPTION_STATUSES))
            .order_by(models.Subscription.branch_id.is_(None), models.Subscription.created_at.desc())
        )
        if branch_uuid:
            stmt = stmt.where((models.Subscription.branch_id == branch_uuid) | (models.Subscription.branch_id.is_(None)))
        else:
            stmt = stmt.where(models.Subscription.branch_id.is_(None))
        row = self.db.scalars(stmt).first()
        return model_to_dict(row) if row else None

    def seat_summary(self, organization_id: str, branch_id: str | None) -> dict[str, Any]:
        subscription = self.active_subscription_for_branch(organization_id, branch_id)
        active = self.count_active_agent_seats(organization_id, branch_id, subscription_id=subscription["id"] if subscription else None)
        limit = int(subscription["agent_seat_limit"]) if subscription else 0
        return {
            "subscription": subscription,
            "agent_seat_limit": limit,
            "active_agent_seats": active,
            "available_agent_seats": max(limit - active, 0),
            "seat_policy": "Only ACTIVE agent seat assignments count. Disabled or released seats free capacity.",
        }

    def count_active_agent_seats(self, organization_id: str, branch_id: str | None, *, subscription_id: str | None = None) -> int:
        stmt = select(func.count(models.AgentSeatAssignment.id)).where(
            models.AgentSeatAssignment.organization_id == to_uuid(organization_id),
            models.AgentSeatAssignment.status == "ACTIVE",
        )
        if branch_id:
            stmt = stmt.where(models.AgentSeatAssignment.branch_id == to_uuid(branch_id))
        if subscription_id:
            stmt = stmt.where(models.AgentSeatAssignment.subscription_id == to_uuid(subscription_id))
        return int(self.db.scalar(stmt) or 0)

    def assign_agent_seat(self, organization_id: str, branch_id: str, user_id: str, *, actor_id: str, subscription_id: str | None = None) -> dict[str, Any]:
        subscription = self._subscription_or_raise(organization_id, branch_id, subscription_id)
        if subscription.status not in ACTIVE_SUBSCRIPTION_STATUSES:
            raise ValueError("subscription_not_active")
        user = self._branch_user_or_raise(organization_id, branch_id, user_id)
        existing = self.db.scalars(
            select(models.AgentSeatAssignment).where(
                models.AgentSeatAssignment.organization_id == to_uuid(organization_id),
                models.AgentSeatAssignment.branch_id == to_uuid(branch_id),
                models.AgentSeatAssignment.user_id == to_uuid(user_id),
                models.AgentSeatAssignment.status == "ACTIVE",
            )
        ).first()
        if existing:
            return model_to_dict(existing) | {"already_active": True}
        active = self.count_active_agent_seats(organization_id, branch_id, subscription_id=str(subscription.id))
        if active >= subscription.agent_seat_limit:
            raise ValueError("agent_seat_limit_exceeded")
        row = models.AgentSeatAssignment(
            organization_id=to_uuid(organization_id),
            branch_id=to_uuid(branch_id),
            user_id=user.id,
            subscription_id=subscription.id,
            status="ACTIVE",
            created_by=to_uuid(actor_id),
            updated_by=to_uuid(actor_id),
        )
        self.db.add(row)
        self.db.flush()
        result = model_to_dict(row)
        AuditLogsRepository(self.db).create_event(
            organization_id,
            actor_id=actor_id,
            action="agent_seat.assigned",
            entity_type="agent_seat_assignment",
            entity_id=result["id"],
            after=result,
        )
        return result

    def release_agent_seat(self, organization_id: str, branch_id: str, user_id: str, *, actor_id: str, status: str = "RELEASED") -> dict[str, Any] | None:
        row = self.db.scalars(
            select(models.AgentSeatAssignment).where(
                models.AgentSeatAssignment.organization_id == to_uuid(organization_id),
                models.AgentSeatAssignment.branch_id == to_uuid(branch_id),
                models.AgentSeatAssignment.user_id == to_uuid(user_id),
                models.AgentSeatAssignment.status == "ACTIVE",
            )
        ).first()
        if row is None:
            return None
        before = model_to_dict(row)
        row.status = status
        row.released_at = datetime.now(timezone.utc)
        row.updated_by = to_uuid(actor_id)
        self.db.flush()
        result = model_to_dict(row)
        AuditLogsRepository(self.db).create_event(
            organization_id,
            actor_id=actor_id,
            action="agent_seat.released" if status == "RELEASED" else "agent_seat.disabled",
            entity_type="agent_seat_assignment",
            entity_id=result["id"],
            before=before,
            after=result,
        )
        return result

    def suspend_subscription(self, organization_id: str, subscription_id: str, *, actor_id: str | None = None, platform_admin_id: str | None = None) -> dict[str, Any]:
        return self._set_subscription_status(organization_id, subscription_id, "SUSPENDED", actor_id=actor_id, platform_admin_id=platform_admin_id)

    def reactivate_subscription(self, organization_id: str, subscription_id: str, *, actor_id: str | None = None, platform_admin_id: str | None = None) -> dict[str, Any]:
        return self._set_subscription_status(organization_id, subscription_id, "ACTIVE", actor_id=actor_id, platform_admin_id=platform_admin_id)

    def _set_subscription_status(self, organization_id: str, subscription_id: str, status: str, *, actor_id: str | None, platform_admin_id: str | None) -> dict[str, Any]:
        row = self.db.scalars(
            select(models.Subscription).where(models.Subscription.organization_id == to_uuid(organization_id), models.Subscription.id == to_uuid(subscription_id))
        ).first()
        if row is None:
            raise ValueError("subscription_not_found")
        before = model_to_dict(row)
        row.status = status
        if status == "CANCELLED":
            row.cancelled_at = datetime.now(timezone.utc)
        self.db.flush()
        result = model_to_dict(row)
        AuditLogsRepository(self.db).create_event(
            organization_id,
            actor_id=actor_id,
            action=f"subscription.{status.lower()}",
            entity_type="subscription",
            entity_id=result["id"],
            before=before,
            after=result | {"platform_admin_id": platform_admin_id},
        )
        return result

    def _subscription_or_raise(self, organization_id: str, branch_id: str, subscription_id: str | None) -> models.Subscription:
        row = None
        if subscription_id:
            row = self.db.scalars(
                select(models.Subscription).where(models.Subscription.organization_id == to_uuid(organization_id), models.Subscription.id == to_uuid(subscription_id))
            ).first()
        if row is None:
            sub = self.active_subscription_for_branch(organization_id, branch_id)
            row = self.db.get(models.Subscription, to_uuid(sub["id"])) if sub else None
        if row is None:
            row = self.db.scalars(
                select(models.Subscription)
                .where(
                    models.Subscription.organization_id == to_uuid(organization_id),
                    (models.Subscription.branch_id == to_uuid(branch_id)) | (models.Subscription.branch_id.is_(None)),
                )
                .order_by(models.Subscription.created_at.desc())
            ).first()
        if row is None:
            raise ValueError("active_subscription_not_found")
        if row.branch_id and str(row.branch_id) != str(branch_id):
            raise ValueError("subscription_branch_mismatch")
        return row

    def _branch_user_or_raise(self, organization_id: str, branch_id: str, user_id: str) -> models.User:
        user = self.db.scalars(
            select(models.User).where(
                models.User.organization_id == to_uuid(organization_id),
                models.User.branch_id == to_uuid(branch_id),
                models.User.id == to_uuid(user_id),
                models.User.status == "ACTIVE",
            )
        ).first()
        if user is None:
            raise ValueError("user_not_found_or_not_active_in_branch")
        return user
