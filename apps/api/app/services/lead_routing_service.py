from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import core as models
from app.repositories.audit_logs_repository import AuditLogsRepository
from app.repositories.base import model_to_dict, to_uuid


class LeadRoutingService:
    """Round-robin branch lead routing foundation for active, seated agents."""

    def __init__(self, db: Session):
        self.db = db

    def active_rule(self, organization_id: str, branch_id: str | None) -> dict[str, Any] | None:
        if not branch_id:
            return None
        row = self.db.scalars(
            select(models.LeadRoutingRule)
            .where(
                models.LeadRoutingRule.organization_id == to_uuid(organization_id),
                models.LeadRoutingRule.branch_id == to_uuid(branch_id),
                models.LeadRoutingRule.status == "ACTIVE",
            )
            .order_by(models.LeadRoutingRule.created_at.desc())
        ).first()
        return model_to_dict(row) if row else None

    def create_rule(self, organization_id: str, branch_id: str, payload: dict[str, Any], *, actor_id: str) -> dict[str, Any]:
        row = models.LeadRoutingRule(
            organization_id=to_uuid(organization_id),
            branch_id=to_uuid(branch_id),
            name=payload.get("name") or "Default branch round-robin",
            strategy=payload.get("strategy") or "ROUND_ROBIN_SEQUENTIAL",
            status=payload.get("status") or "ACTIVE",
            max_open_leads_per_agent=payload.get("max_open_leads_per_agent"),
            respect_agent_availability=bool(payload.get("respect_agent_availability", True)),
            metadata_json=payload.get("metadata") or {},
        )
        self.db.add(row)
        self.db.flush()
        result = model_to_dict(row)
        AuditLogsRepository(self.db).create_event(organization_id, actor_id=actor_id, action="lead_routing_rule.created", entity_type="lead_routing_rule", entity_id=result["id"], after=result)
        return result

    def eligible_agents(self, organization_id: str, branch_id: str, *, rule: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        rule = rule or {}
        org_uuid = to_uuid(organization_id)
        branch_uuid = to_uuid(branch_id)
        stmt = (
            select(models.User, models.AgentAvailability)
            .join(
                models.AgentSeatAssignment,
                (models.AgentSeatAssignment.user_id == models.User.id)
                & (models.AgentSeatAssignment.organization_id == models.User.organization_id)
                & (models.AgentSeatAssignment.branch_id == models.User.branch_id)
                & (models.AgentSeatAssignment.status == "ACTIVE"),
            )
            .join(
                models.AgentAvailability,
                (models.AgentAvailability.user_id == models.User.id)
                & (models.AgentAvailability.organization_id == models.User.organization_id)
                & (models.AgentAvailability.branch_id == models.User.branch_id),
                isouter=True,
            )
            .where(
                models.User.organization_id == org_uuid,
                models.User.branch_id == branch_uuid,
                models.User.role_name == "AGENT",
                models.User.status == "ACTIVE",
            )
            .order_by(models.User.full_name, models.User.id)
        )
        rows = []
        for user, availability in self.db.execute(stmt).all():
            availability_status = availability.status if availability else "AVAILABLE"
            if rule.get("respect_agent_availability", True) and availability_status not in {"AVAILABLE"}:
                continue
            open_leads = self._open_lead_count(organization_id, str(user.id))
            max_open = availability.max_open_leads if availability and availability.max_open_leads is not None else rule.get("max_open_leads_per_agent")
            if max_open is not None and open_leads >= int(max_open):
                continue
            rows.append(model_to_dict(user) | {"availability_status": availability_status, "open_leads": open_leads, "max_open_leads": max_open})
        return rows

    def assign_next(
        self,
        organization_id: str,
        branch_id: str,
        *,
        actor_id: str | None,
        lead_id: str | None = None,
        conversation_id: str | None = None,
        reason: str = "round_robin",
    ) -> dict[str, Any]:
        rule = self.active_rule(organization_id, branch_id)
        if rule is None:
            event = self._create_assignment_event(organization_id, branch_id, actor_id=actor_id, lead_id=lead_id, conversation_id=conversation_id, status="UNASSIGNED_NO_ELIGIBLE_AGENT", reason="no_active_routing_rule", assigned_agent_id=None, routing_rule_id=None)
            return event | {"blocked_reason": "no_active_routing_rule"}
        eligible = self.eligible_agents(organization_id, branch_id, rule=rule)
        if not eligible:
            event = self._create_assignment_event(organization_id, branch_id, actor_id=actor_id, lead_id=lead_id, conversation_id=conversation_id, status="UNASSIGNED_NO_ELIGIBLE_AGENT", reason="no_eligible_agent", assigned_agent_id=None, routing_rule_id=rule["id"])
            return event | {"blocked_reason": "no_eligible_agent"}
        sequence = self._next_sequence_number(organization_id, branch_id)
        selected = eligible[(sequence - 1) % len(eligible)]
        previous_agent_id = None
        if lead_id:
            lead = self.db.get(models.Lead, to_uuid(lead_id))
            if lead and lead.organization_id == to_uuid(organization_id):
                previous_agent_id = str(lead.owner_id) if lead.owner_id else None
                lead.owner_id = to_uuid(selected["id"])
        event = self._create_assignment_event(
            organization_id,
            branch_id,
            actor_id=actor_id,
            lead_id=lead_id,
            conversation_id=conversation_id,
            status="REASSIGNED" if previous_agent_id else "ASSIGNED",
            reason=reason,
            assigned_agent_id=selected["id"],
            previous_agent_id=previous_agent_id,
            routing_rule_id=rule["id"],
            sequence=sequence,
        )
        AuditLogsRepository(self.db).create_event(
            organization_id,
            actor_id=actor_id,
            action="lead_routing.assigned",
            entity_type="lead_assignment_event",
            entity_id=event["id"],
            after=event | {"selected_agent": selected, "outbound_sent": False},
        )
        return event | {"assigned_agent": selected, "outbound_sent": False}

    def _open_lead_count(self, organization_id: str, user_id: str) -> int:
        return int(
            self.db.scalar(
                select(func.count(models.Lead.id)).where(
                    models.Lead.organization_id == to_uuid(organization_id),
                    models.Lead.owner_id == to_uuid(user_id),
                    models.Lead.status.not_in(["COMPLETED", "CLOSED_LOST", "SUPPRESSED"]),
                )
            )
            or 0
        )

    def _next_sequence_number(self, organization_id: str, branch_id: str) -> int:
        current = self.db.scalar(
            select(func.max(models.LeadAssignmentEvent.assignment_sequence_number)).where(
                models.LeadAssignmentEvent.organization_id == to_uuid(organization_id),
                models.LeadAssignmentEvent.branch_id == to_uuid(branch_id),
            )
        )
        return int(current or 0) + 1

    def _create_assignment_event(
        self,
        organization_id: str,
        branch_id: str,
        *,
        actor_id: str | None,
        lead_id: str | None,
        conversation_id: str | None,
        status: str,
        reason: str,
        assigned_agent_id: str | None,
        routing_rule_id: str | None,
        previous_agent_id: str | None = None,
        sequence: int | None = None,
    ) -> dict[str, Any]:
        row = models.LeadAssignmentEvent(
            organization_id=to_uuid(organization_id),
            branch_id=to_uuid(branch_id),
            lead_id=to_uuid(lead_id) if lead_id else None,
            conversation_id=to_uuid(conversation_id) if conversation_id else None,
            assigned_agent_id=to_uuid(assigned_agent_id) if assigned_agent_id else None,
            previous_agent_id=to_uuid(previous_agent_id) if previous_agent_id else None,
            routing_rule_id=to_uuid(routing_rule_id) if routing_rule_id else None,
            assignment_reason=reason,
            assignment_sequence_number=sequence,
            status=status,
            created_by=to_uuid(actor_id) if actor_id else None,
        )
        self.db.add(row)
        self.db.flush()
        event = model_to_dict(row)
        if status == "UNASSIGNED_NO_ELIGIBLE_AGENT":
            AuditLogsRepository(self.db).create_event(organization_id, actor_id=actor_id, action="lead_routing.unassigned", entity_type="lead_assignment_event", entity_id=event["id"], after=event)
        return event
