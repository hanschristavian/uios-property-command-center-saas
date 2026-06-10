from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import core as models
from app.repositories.base import to_uuid


class PerformanceMetricsService:
    """Branch performance rollups for routing, WABA review, and action cadence."""

    def __init__(self, db: Session):
        self.db = db

    def branch_performance(self, organization_id: str, branch_id: str | None) -> dict[str, Any]:
        org_id = to_uuid(organization_id)
        branch_uuid = to_uuid(branch_id) if branch_id else None
        users = self.db.scalars(
            select(models.User).where(
                models.User.organization_id == org_id,
                *((models.User.branch_id == branch_uuid,) if branch_uuid else ()),
                models.User.role_name == "AGENT",
            )
        ).all()
        agent_rows = []
        for user in users:
            assigned_count = int(
                self.db.scalar(
                    select(func.count(models.LeadAssignmentEvent.id)).where(
                        models.LeadAssignmentEvent.organization_id == org_id,
                        models.LeadAssignmentEvent.assigned_agent_id == user.id,
                    )
                )
                or 0
            )
            open_leads = int(
                self.db.scalar(
                    select(func.count(models.Lead.id)).where(
                        models.Lead.organization_id == org_id,
                        models.Lead.owner_id == user.id,
                        models.Lead.status.not_in(["COMPLETED", "CLOSED_LOST", "SUPPRESSED"]),
                    )
                )
                or 0
            )
            agent_rows.append({"agent_id": str(user.id), "agent": user.full_name, "leads_assigned": assigned_count, "open_leads": open_leads})
        return {
            "branch_id": branch_id,
            "agents": agent_rows,
            "unassigned_leads": self._count_assignment_status(organization_id, branch_id, "UNASSIGNED_NO_ELIGIBLE_AGENT"),
            "routing": self.routing_metrics(organization_id, branch_id),
            "action_metrics": self._action_metrics(organization_id, branch_id),
            "sla_buckets": self._sla_buckets(organization_id, branch_id),
            "metric_labels": {
                "first_agent_action_time": "Time until first audited agent action; no outbound send is implied.",
                "first_draft_time": "Time until draft creation; approval still does not send.",
            },
        }

    def agent_performance(self, organization_id: str, branch_id: str | None) -> dict[str, Any]:
        return {"agents": self.branch_performance(organization_id, branch_id)["agents"]}

    def routing_metrics(self, organization_id: str, branch_id: str | None) -> dict[str, Any]:
        org_id = to_uuid(organization_id)
        stmt = select(models.LeadAssignmentEvent.status, func.count(models.LeadAssignmentEvent.id)).where(models.LeadAssignmentEvent.organization_id == org_id)
        if branch_id:
            stmt = stmt.where(models.LeadAssignmentEvent.branch_id == to_uuid(branch_id))
        stmt = stmt.group_by(models.LeadAssignmentEvent.status)
        by_status = {status: int(count) for status, count in self.db.execute(stmt).all()}
        assigned = int(by_status.get("ASSIGNED", 0) + by_status.get("REASSIGNED", 0))
        return {
            "assignments_by_status": by_status,
            "assigned_total": assigned,
            "unassigned_total": int(by_status.get("UNASSIGNED_NO_ELIGIBLE_AGENT", 0)),
            "average_inbound_to_assigned_seconds": self._average_inbound_to_assigned_seconds(organization_id, branch_id),
        }

    def _count_assignment_status(self, organization_id: str, branch_id: str | None, status: str) -> int:
        stmt = select(func.count(models.LeadAssignmentEvent.id)).where(models.LeadAssignmentEvent.organization_id == to_uuid(organization_id), models.LeadAssignmentEvent.status == status)
        if branch_id:
            stmt = stmt.where(models.LeadAssignmentEvent.branch_id == to_uuid(branch_id))
        return int(self.db.scalar(stmt) or 0)

    def _average_inbound_to_assigned_seconds(self, organization_id: str, branch_id: str | None) -> float | None:
        stmt = (
            select(models.LeadAssignmentEvent, models.Message)
            .join(models.Message, models.Message.conversation_id == models.LeadAssignmentEvent.conversation_id, isouter=True)
            .where(models.LeadAssignmentEvent.organization_id == to_uuid(organization_id), models.LeadAssignmentEvent.assigned_agent_id.is_not(None))
        )
        if branch_id:
            stmt = stmt.where(models.LeadAssignmentEvent.branch_id == to_uuid(branch_id))
        deltas = []
        for event, message in self.db.execute(stmt).all():
            if not message:
                continue
            start = message.created_at
            end = event.created_at
            if start and end:
                deltas.append(max((end - start).total_seconds(), 0))
        if not deltas:
            return None
        return round(sum(deltas) / len(deltas), 2)

    def _action_metrics(self, organization_id: str, branch_id: str | None) -> dict[str, int]:
        stmt = select(models.AuditLog).where(models.AuditLog.organization_id == to_uuid(organization_id), models.AuditLog.action == "agent_action.status_changed")
        rows = self.db.scalars(stmt).all()
        counts = {"done": 0, "snoozed": 0, "nurtured": 0, "suppressed": 0}
        for row in rows:
            state = (row.after or {}).get("action_state") if isinstance(row.after, dict) else {}
            if branch_id and state.get("branch_id") not in {branch_id, None, ""}:
                continue
            outcome = str(state.get("outcome") or "").lower()
            if outcome == "done":
                counts["done"] += 1
            elif "snooze" in outcome:
                counts["snoozed"] += 1
            elif "nurture" in outcome:
                counts["nurtured"] += 1
            elif "suppress" in outcome or "suppressed" in outcome:
                counts["suppressed"] += 1
        return counts

    def _sla_buckets(self, organization_id: str, branch_id: str | None) -> dict[str, int]:
        now = datetime.now(timezone.utc)
        stmt = select(models.Task).where(models.Task.organization_id == to_uuid(organization_id), models.Task.status.not_in(["COMPLETED", "DONE"]))
        if branch_id:
            stmt = stmt.where(models.Task.branch_id == to_uuid(branch_id))
        buckets = {"overdue": 0, "due_today": 0, "future": 0, "missing_due_at": 0}
        for task in self.db.scalars(stmt).all():
            if task.due_at is None:
                buckets["missing_due_at"] += 1
                continue
            due_at = task.due_at if task.due_at.tzinfo else task.due_at.replace(tzinfo=timezone.utc)
            if due_at < now:
                buckets["overdue"] += 1
            elif due_at.date() == now.date():
                buckets["due_today"] += 1
            else:
                buckets["future"] += 1
        return buckets
