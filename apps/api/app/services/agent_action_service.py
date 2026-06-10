from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import core as models
from app.repositories.base import model_to_dict, to_uuid
from property_core.action_state import contact_keys, stable_action_id, suppression_for_item, suppress_until_for_outcome


ACTION_STATUS_AUDIT = "agent_action.status_changed"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _branch_filter(stmt: Any, model: Any, branch_id: str | None) -> Any:
    if branch_id and "branch_id" in model.__table__.columns.keys():
        return stmt.where(model.branch_id == to_uuid(branch_id))
    return stmt


def _iso(value: Any) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value or "")


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class AgentActionService:
    """DB-backed next-best-action service ported from local UIOS action-state behavior."""

    def __init__(self, db: Session):
        self.db = db

    def today_actions(self, organization_id: str, branch_id: str | None = None, *, now: datetime | None = None) -> dict[str, Any]:
        current = now or _now()
        status_rows = self._status_rows(organization_id, branch_id)
        candidates = [*self._lead_actions(organization_id, branch_id, current), *self._task_actions(organization_id, branch_id, current), *self._waba_actions(organization_id, branch_id)]
        visible: list[dict[str, Any]] = []
        suppressed_count = 0
        for action in candidates:
            suppression = suppression_for_item(action, action_id=str(action["action_id"]), status_rows=status_rows, now=current)
            if suppression.get("suppressed"):
                suppressed_count += 1
                continue
            visible.append(action | {"suppression": suppression})
        visible.sort(key=lambda item: (item.get("priority_sort", 99), item.get("due_at") or "", item.get("action_id") or ""))
        return {
            "actions": visible,
            "summary": {
                "count": len(visible),
                "suppressed_hidden": suppressed_count,
                "overdue": sum(1 for item in visible if item.get("state") == "OVERDUE"),
                "waba_needs_reply": sum(1 for item in visible if item.get("action_type") == "waba_reply"),
                "generated_at": current.isoformat(),
            },
        }

    def record_action_status(
        self,
        organization_id: str,
        action_id: str,
        outcome: str,
        *,
        actor_id: str,
        branch_id: str | None = None,
        reason: str = "",
        now: datetime | None = None,
    ) -> dict[str, Any] | None:
        current = now or _now()
        visible = self.today_actions(organization_id, branch_id, now=current)["actions"]
        action = next((item for item in visible if item.get("action_id") == action_id), None)
        if action is None:
            return None
        status, stored_outcome, suppress_until = suppress_until_for_outcome(outcome, now=current)
        return {
            "action_id": action_id,
            "contact_id": action.get("contact_id"),
            "lead_id": action.get("lead_id"),
            "conversation_id": action.get("conversation_id"),
            "display_name": action.get("display_name") or action.get("title") or "",
            "phone_wa": action.get("phone_wa") or action.get("normalized_phone") or "",
            "contact_keys": contact_keys(action),
            "action_type": action.get("action_type") or "other",
            "status": status,
            "reason": reason or stored_outcome,
            "outcome": stored_outcome,
            "updated_at": current.isoformat(),
            "suppress_until": suppress_until.isoformat() if suppress_until else "",
            "source": "dashboard",
            "branch_id": branch_id or action.get("branch_id"),
            "actor_id": actor_id,
            "outbound_sent": False,
        }

    def _status_rows(self, organization_id: str, branch_id: str | None = None) -> list[dict[str, Any]]:
        org_id = to_uuid(organization_id)
        rows = self.db.scalars(
            select(models.AuditLog)
            .where(models.AuditLog.organization_id == org_id, models.AuditLog.action == ACTION_STATUS_AUDIT)
            .order_by(models.AuditLog.created_at.desc())
            .limit(1000)
        ).all()
        status_rows: list[dict[str, Any]] = []
        for row in rows:
            payload = (row.after or {}).get("action_state") if isinstance(row.after, dict) else None
            if not isinstance(payload, dict):
                continue
            payload_branch = str(payload.get("branch_id") or "")
            if branch_id and payload_branch and payload_branch != branch_id:
                continue
            status_rows.append(payload | {"created_at": row.created_at.isoformat() if row.created_at else ""})
        return status_rows

    def _lead_actions(self, organization_id: str, branch_id: str | None, current: datetime) -> list[dict[str, Any]]:
        org_id = to_uuid(organization_id)
        stmt = (
            select(models.Lead, models.Contact)
            .join(models.Contact, models.Contact.id == models.Lead.contact_id, isouter=True)
            .where(
                models.Lead.organization_id == org_id,
                models.Lead.status.not_in(["COMPLETED", "CLOSED_LOST", "SUPPRESSED"]),
                or_(models.Lead.next_action_at == None, models.Lead.next_action_at <= current),  # noqa: E711
            )
            .limit(200)
        )
        stmt = _branch_filter(stmt, models.Lead, branch_id)
        actions = []
        for lead, contact in self.db.execute(stmt).all():
            lead_payload = model_to_dict(lead)
            contact_payload = model_to_dict(contact) if contact else {}
            next_action_at = _aware(lead.next_action_at)
            state = "OVERDUE" if next_action_at and next_action_at < current else "DUE" if next_action_at else "NEEDS_NEXT_ACTION"
            item = {
                "record_id": str(lead.id),
                "lead_id": str(lead.id),
                "contact_id": str(lead.contact_id) if lead.contact_id else "",
                "display_name": contact_payload.get("display_name") or "Unassigned lead",
                "phone_wa": contact_payload.get("normalized_phone") or "",
                "source": "crm_action",
                "reason": "lead has no next_action_at" if next_action_at is None else "lead next_action_at is due or overdue",
                "next_reminder_at": _iso(next_action_at),
                "next_action_note": lead.notes or "",
            }
            action_id = stable_action_id(item, "followup", "lead_next_action")
            blocked_reasons = ["do_not_contact"] if contact_payload.get("do_not_contact") else []
            actions.append(
                {
                    **item,
                    "action_id": action_id,
                    "action_type": "followup",
                    "entity_type": "lead",
                    "entity_id": str(lead.id),
                    "branch_id": str(lead.branch_id) if lead.branch_id else None,
                    "owner_id": str(lead.owner_id) if lead.owner_id else None,
                    "lead_status": lead.status,
                    "lead_stage": lead.lifecycle_stage,
                    "score": lead.score,
                    "due_at": _iso(next_action_at),
                    "state": state,
                    "priority_sort": 1 if state == "OVERDUE" else 2 if state == "DUE" else 5,
                    "blocked_reasons": blocked_reasons,
                    "allowed_actions": ["done", "snooze", "nurture", "suppress"],
                    "why_am_i_seeing_this": {
                        "trigger": item["reason"],
                        "next_action_at": _iso(next_action_at),
                        "lead_status": lead.status,
                        "lead_stage": lead.lifecycle_stage,
                        "score": lead.score,
                        "blocked_reasons": blocked_reasons,
                    },
                    "lead": lead_payload,
                }
            )
        return actions

    def _task_actions(self, organization_id: str, branch_id: str | None, current: datetime) -> list[dict[str, Any]]:
        org_id = to_uuid(organization_id)
        stmt = (
            select(models.Task)
            .where(
                models.Task.organization_id == org_id,
                models.Task.task_type.in_(["FOLLOW_UP", "SURVEY"]),
                models.Task.status.not_in(["COMPLETED", "DONE"]),
                models.Task.due_at <= current,
            )
            .limit(200)
        )
        stmt = _branch_filter(stmt, models.Task, branch_id)
        rows = self.db.scalars(stmt).all()
        actions = []
        for task in rows:
            item = {
                "record_id": str(task.lead_id or task.id),
                "lead_id": str(task.lead_id) if task.lead_id else "",
                "display_name": task.title,
                "source": "crm_action",
                "reason": "survey follow-up due" if task.task_type == "SURVEY" else "follow-up task due",
                "next_reminder_at": _iso(task.due_at),
            }
            action_type = "survey_followup" if task.task_type == "SURVEY" else "followup"
            actions.append(
                {
                    **item,
                    "action_id": stable_action_id(item, action_type, f"task:{task.id}"),
                    "action_type": action_type,
                    "entity_type": "task",
                    "entity_id": str(task.id),
                    "task_id": str(task.id),
                    "branch_id": str(task.branch_id) if task.branch_id else None,
                    "assigned_user_id": str(task.assigned_user_id) if task.assigned_user_id else None,
                    "due_at": _iso(task.due_at),
                    "state": "OVERDUE" if _aware(task.due_at) and _aware(task.due_at) < current else "DUE",
                    "priority_sort": 0 if _aware(task.due_at) and _aware(task.due_at) < current else 3,
                    "blocked_reasons": [],
                    "allowed_actions": ["done", "snooze", "nurture", "suppress"],
                    "why_am_i_seeing_this": {"trigger": item["reason"], "task_type": task.task_type, "due_at": _iso(task.due_at)},
                }
            )
        return actions

    def _waba_actions(self, organization_id: str, branch_id: str | None) -> list[dict[str, Any]]:
        org_id = to_uuid(organization_id)
        stmt = (
            select(models.Conversation, models.Contact)
            .join(models.Contact, models.Contact.id == models.Conversation.contact_id, isouter=True)
            .where(models.Conversation.organization_id == org_id, models.Conversation.status == "NEEDS_REPLY")
            .limit(200)
        )
        stmt = _branch_filter(stmt, models.Conversation, branch_id)
        actions = []
        for conversation, contact in self.db.execute(stmt).all():
            latest_inbound = self.db.scalars(
                select(models.Message)
                .where(
                    models.Message.organization_id == org_id,
                    models.Message.conversation_id == conversation.id,
                    models.Message.direction == "INBOUND",
                )
                .order_by(models.Message.created_at.desc())
                .limit(1)
            ).first()
            contact_payload = model_to_dict(contact) if contact else {}
            item = {
                "record_id": str(conversation.id),
                "conversation_id": str(conversation.id),
                "contact_id": str(conversation.contact_id) if conversation.contact_id else "",
                "display_name": contact_payload.get("display_name") or "WABA inbound",
                "phone_wa": contact_payload.get("normalized_phone") or "",
                "source": "waba_inbox",
                "reason": "latest inbound WABA message needs manual review",
                "next_action_note": latest_inbound.body if latest_inbound else "",
            }
            blocked_reasons = ["do_not_contact"] if contact_payload.get("do_not_contact") else []
            actions.append(
                {
                    **item,
                    "action_id": stable_action_id(item, "waba_reply", "waba_needs_reply"),
                    "action_type": "waba_reply",
                    "entity_type": "conversation",
                    "entity_id": str(conversation.id),
                    "branch_id": str(conversation.branch_id) if conversation.branch_id else None,
                    "due_at": _iso(conversation.latest_message_at or (latest_inbound.created_at if latest_inbound else None)),
                    "state": "NEEDS_REPLY",
                    "priority_sort": 1,
                    "blocked_reasons": blocked_reasons,
                    "allowed_actions": ["done", "snooze", "nurture", "suppress"],
                    "why_am_i_seeing_this": {
                        "trigger": item["reason"],
                        "conversation_status": conversation.status,
                        "latest_inbound_preview": latest_inbound.body[:160] if latest_inbound else "",
                        "blocked_reasons": blocked_reasons,
                        "outbound_allowed": False,
                    },
                }
            )
        return actions
