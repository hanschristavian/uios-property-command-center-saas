from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import core as models
from .base import to_uuid


class DashboardRepository:
    def __init__(self, db: Session):
        self.db = db

    def manager_payload(self, organization_id: str, branch_id: str | None = None) -> dict:
        org_id = to_uuid(organization_id)
        branch_uuid = to_uuid(branch_id) if branch_id else None
        now = datetime.now(timezone.utc)
        active_lead_statuses = ["COMPLETED", "CLOSED_LOST", "SUPPRESSED"]

        def scoped(stmt, model):
            stmt = stmt.where(model.organization_id == org_id)
            if branch_uuid is not None and "branch_id" in model.__table__.columns.keys():
                stmt = stmt.where(model.branch_id == branch_uuid)
            return stmt

        lead_rows = self.db.execute(scoped(select(models.Lead.lifecycle_stage, func.count()).group_by(models.Lead.lifecycle_stage), models.Lead)).all()
        lead_status_rows = self.db.execute(scoped(select(models.Lead.status, func.count()).group_by(models.Lead.status), models.Lead)).all()
        overdue_tasks = self.db.scalars(scoped(select(models.Task).where(models.Task.status != "COMPLETED", models.Task.task_type == "FOLLOW_UP", models.Task.due_at < now), models.Task)).all()
        survey_tasks = self.db.scalars(scoped(select(models.Task).where(models.Task.task_type == "SURVEY", models.Task.status != "COMPLETED"), models.Task)).all()
        agents = self.db.scalars(scoped(select(models.User).where(models.User.role_name == "AGENT"), models.User)).all()
        pending_approvals = self.db.scalar(scoped(select(func.count()).select_from(models.Approval).where(models.Approval.status == "WAITING_APPROVAL"), models.Approval)) or 0
        needs_reply = self.db.scalar(scoped(select(func.count()).select_from(models.Conversation).where(models.Conversation.status == "NEEDS_REPLY"), models.Conversation)) or 0
        match_count = self.db.scalar(scoped(select(func.count()).select_from(models.Match).where(models.Match.status == "CANDIDATE"), models.Match)) or 0
        unowned_leads = self.db.scalars(
            scoped(
                select(models.Lead)
                .where(models.Lead.owner_id.is_(None), models.Lead.status.not_in(active_lead_statuses))
                .order_by(models.Lead.created_at.desc())
                .limit(10),
                models.Lead,
            )
        ).all()
        stale_leads = self.db.scalars(
            scoped(
                select(models.Lead)
                .where(models.Lead.next_action_at.is_(None), models.Lead.status.not_in(active_lead_statuses))
                .order_by(models.Lead.created_at.desc())
                .limit(10),
                models.Lead,
            )
        ).all()
        import_warning_rows = self.db.scalars(
            scoped(
                select(models.ImportRow)
                .where(models.ImportRow.status.in_(["WARNING", "REJECTED", "DUPLICATE", "DUPLICATE_AT_COMMIT"]))
                .order_by(models.ImportRow.created_at.desc())
                .limit(10),
                models.ImportRow,
            )
        ).all()
        latest_messages = self.db.scalars(
            scoped(select(models.Message).where(models.Message.direction == "INBOUND"), models.Message)
            .order_by(models.Message.created_at.desc())
            .limit(5)
        ).all()
        return {
            "branch_id": str(branch_uuid) if branch_uuid else None,
            "leads_by_stage": {stage or "UNKNOWN": count for stage, count in lead_rows},
            "leads_by_status": {status or "UNKNOWN": count for status, count in lead_status_rows},
            "overdue_followups": [{"id": str(task.id), "title": task.title, "due_at": task.due_at.isoformat() if task.due_at else None, "assigned_user_id": str(task.assigned_user_id) if task.assigned_user_id else None} for task in overdue_tasks],
            "surveys_today": [{"id": str(task.id), "title": task.title, "due_at": task.due_at.isoformat() if task.due_at else None} for task in survey_tasks],
            "agent_workload": [
                {
                    "agent_id": str(agent.id),
                    "agent": agent.full_name,
                    "open_tasks": self.db.scalar(
                        scoped(
                            select(func.count()).select_from(models.Task).where(models.Task.assigned_user_id == agent.id, models.Task.status != "COMPLETED"),
                            models.Task,
                        )
                    )
                    or 0,
                }
                for agent in agents
            ],
            "pending_approvals": pending_approvals,
            "waba_needs_reply": needs_reply,
            "latest_waba_inbound": [
                {"id": str(message.id), "conversation_id": str(message.conversation_id), "body": message.body, "status": message.status, "created_at": message.created_at.isoformat() if message.created_at else None}
                for message in latest_messages
            ],
            "top_match_opportunities": [{"count": match_count}],
            "leakage_summary": {
                "unowned_leads_count": len(unowned_leads),
                "stale_leads_count": len(stale_leads),
                "overdue_followups_count": len(overdue_tasks),
                "waba_needs_reply_count": needs_reply,
                "import_warnings_count": len(import_warning_rows),
                "unowned_leads": [
                    {
                        "id": str(lead.id),
                        "status": lead.status,
                        "lifecycle_stage": lead.lifecycle_stage,
                        "score": lead.score,
                        "branch_id": str(lead.branch_id) if lead.branch_id else None,
                    }
                    for lead in unowned_leads
                ],
                "stale_leads": [
                    {
                        "id": str(lead.id),
                        "status": lead.status,
                        "lifecycle_stage": lead.lifecycle_stage,
                        "score": lead.score,
                        "branch_id": str(lead.branch_id) if lead.branch_id else None,
                    }
                    for lead in stale_leads
                ],
                "import_warnings": [
                    {
                        "id": str(row.id),
                        "status": row.status,
                        "row_number": row.row_number,
                        "source_message_key": row.source_message_key,
                        "parse_confidence": row.parse_confidence,
                        "warnings": row.warnings or [],
                    }
                    for row in import_warning_rows
                ],
            },
            "operator_workflow_status": [
                {"workflow": "Import/backfill", "status": "SUPERVISED_ONLY", "detail": f"{len(import_warning_rows)} warning rows"},
                {"workflow": "Search/match", "status": "DETERMINISTIC", "detail": f"{match_count} candidate matches"},
                {"workflow": "Agent actions", "status": "AUDITED_MANUAL", "detail": f"{len(overdue_tasks)} overdue follow-ups"},
                {"workflow": "Outbound", "status": "DISABLED", "detail": "Draft and approval only"},
            ],
            "blocked_items": ["WABA outbound disabled in MVP"],
        }

    def hq_payload(self, organization_id: str) -> dict:
        org_id = to_uuid(organization_id)
        branches = self.db.scalars(select(models.Branch).where(models.Branch.organization_id == org_id)).all()
        return {
            "branch_comparison": [{"id": str(branch.id), "name": branch.name, "city": branch.city, "status": branch.status} for branch in branches],
            "pipeline_summary": self.manager_payload(organization_id),
            "future_expansion": ["regional rollup", "agent performance", "area momentum"],
        }

    def branch_analytics(self, organization_id: str, branch_id: str | None = None) -> dict:
        org_id = to_uuid(organization_id)
        branch_uuid = to_uuid(branch_id) if branch_id else None

        def scoped(stmt, model):
            stmt = stmt.where(model.organization_id == org_id)
            if branch_uuid is not None and "branch_id" in model.__table__.columns.keys():
                stmt = stmt.where(model.branch_id == branch_uuid)
            return stmt

        lead_stage_rows = self.db.execute(scoped(select(models.Lead.lifecycle_stage, func.count()).group_by(models.Lead.lifecycle_stage), models.Lead)).all()
        overdue = self.db.scalar(scoped(select(func.count()).select_from(models.Task).where(models.Task.status != "COMPLETED", models.Task.task_type == "FOLLOW_UP", models.Task.due_at < datetime.now(timezone.utc)), models.Task)) or 0
        surveys = self.db.scalar(scoped(select(func.count()).select_from(models.Task).where(models.Task.task_type == "SURVEY", models.Task.status != "COMPLETED"), models.Task)) or 0
        approvals = self.db.scalar(scoped(select(func.count()).select_from(models.Approval).where(models.Approval.status == "WAITING_APPROVAL"), models.Approval)) or 0
        needs_reply = self.db.scalar(scoped(select(func.count()).select_from(models.Conversation).where(models.Conversation.status == "NEEDS_REPLY"), models.Conversation)) or 0
        matches = self.db.scalar(scoped(select(func.count()).select_from(models.Match).where(models.Match.status == "CANDIDATE"), models.Match)) or 0
        value_rows = self.db.execute(scoped(select(models.ValueCheck.verdict, func.count()).group_by(models.ValueCheck.verdict), models.ValueCheck)).all()
        import_warning_rows = self.db.execute(scoped(select(models.ImportRow.status, func.count()).group_by(models.ImportRow.status), models.ImportRow)).all()
        return {
            "branch_id": str(branch_uuid) if branch_uuid else None,
            "leads_by_stage": {stage or "UNKNOWN": count for stage, count in lead_stage_rows},
            "overdue_followups": overdue,
            "survey_tasks": surveys,
            "approvals_pending": approvals,
            "waba_needs_reply": needs_reply,
            "match_opportunities": matches,
            "deal_radar_counts": {verdict or "UNKNOWN": count for verdict, count in value_rows},
            "import_quality": {status or "UNKNOWN": count for status, count in import_warning_rows},
            "blocked_items": ["WABA outbound disabled in MVP"],
        }

    def hq_analytics(self, organization_id: str) -> dict:
        org_id = to_uuid(organization_id)
        branches = self.db.scalars(select(models.Branch).where(models.Branch.organization_id == org_id)).all()
        branch_rows = []
        for branch in branches:
            analytics = self.branch_analytics(organization_id, str(branch.id))
            branch_rows.append({
                "branch_id": str(branch.id),
                "name": branch.name,
                "city": branch.city,
                "status": branch.status,
                "overdue_followups": analytics["overdue_followups"],
                "waba_needs_reply": analytics["waba_needs_reply"],
                "approvals_pending": analytics["approvals_pending"],
                "match_opportunities": analytics["match_opportunities"],
            })
        return {"branch_comparison": branch_rows, "pipeline": self.pipeline_analytics(organization_id), "areas": self.area_analytics(organization_id)}

    def agent_analytics(self, organization_id: str, branch_id: str | None = None) -> dict:
        org_id = to_uuid(organization_id)
        branch_uuid = to_uuid(branch_id) if branch_id else None
        stmt = select(models.User).where(models.User.organization_id == org_id, models.User.role_name == "AGENT")
        if branch_uuid:
            stmt = stmt.where(models.User.branch_id == branch_uuid)
        agents = self.db.scalars(stmt).all()
        rows = []
        for agent in agents:
            task_stmt = select(func.count()).select_from(models.Task).where(models.Task.organization_id == org_id, models.Task.assigned_user_id == agent.id, models.Task.status != "COMPLETED")
            lead_stmt = select(func.count()).select_from(models.Lead).where(models.Lead.organization_id == org_id, models.Lead.owner_id == agent.id)
            if branch_uuid:
                task_stmt = task_stmt.where(models.Task.branch_id == branch_uuid)
                lead_stmt = lead_stmt.where(models.Lead.branch_id == branch_uuid)
            open_tasks = self.db.scalar(task_stmt) or 0
            owned_leads = self.db.scalar(lead_stmt) or 0
            rows.append({"agent_id": str(agent.id), "agent": agent.full_name, "open_tasks": open_tasks, "owned_leads": owned_leads, "status": agent.status})
        return {"agents": rows}

    def area_analytics(self, organization_id: str) -> dict:
        org_id = to_uuid(organization_id)
        demand_rows = self.db.execute(select(models.BuyerRequest.preferred_area, func.count(), func.min(models.BuyerRequest.budget_min), func.max(models.BuyerRequest.budget_max)).where(models.BuyerRequest.organization_id == org_id).group_by(models.BuyerRequest.preferred_area)).all()
        supply_rows = self.db.execute(select(models.Listing.area, func.count(), func.min(models.Listing.price), func.max(models.Listing.price)).where(models.Listing.organization_id == org_id).group_by(models.Listing.area)).all()
        comp_rows = self.db.execute(select(models.SoldComp.area, func.count()).where(models.SoldComp.organization_id == org_id).group_by(models.SoldComp.area)).all()
        areas: dict[str, dict] = {}
        for area, count, budget_min, budget_max in demand_rows:
            key = area or "UNKNOWN"
            areas.setdefault(key, {})["buyer_demand"] = count
            areas[key]["buyer_budget_min"] = budget_min
            areas[key]["buyer_budget_max"] = budget_max
        for area, count, price_min, price_max in supply_rows:
            key = area or "UNKNOWN"
            areas.setdefault(key, {})["active_supply"] = count
            areas[key]["listing_price_min"] = price_min
            areas[key]["listing_price_max"] = price_max
        for area, count in comp_rows:
            key = area or "UNKNOWN"
            areas.setdefault(key, {})["sold_comp_evidence_count"] = count
        return {"areas": [{"area": area, **metrics} for area, metrics in sorted(areas.items())]}

    def pipeline_analytics(self, organization_id: str) -> dict:
        org_id = to_uuid(organization_id)
        lead_stage_rows = self.db.execute(select(models.Lead.lifecycle_stage, func.count()).where(models.Lead.organization_id == org_id).group_by(models.Lead.lifecycle_stage)).all()
        lead_status_rows = self.db.execute(select(models.Lead.status, func.count()).where(models.Lead.organization_id == org_id).group_by(models.Lead.status)).all()
        listing_status_rows = self.db.execute(select(models.Listing.status, func.count()).where(models.Listing.organization_id == org_id).group_by(models.Listing.status)).all()
        request_status_rows = self.db.execute(select(models.BuyerRequest.status, func.count()).where(models.BuyerRequest.organization_id == org_id).group_by(models.BuyerRequest.status)).all()
        return {
            "leads_by_stage": {stage or "UNKNOWN": count for stage, count in lead_stage_rows},
            "leads_by_status": {status or "UNKNOWN": count for status, count in lead_status_rows},
            "listings_by_status": {status or "UNKNOWN": count for status, count in listing_status_rows},
            "buyer_requests_by_status": {status or "UNKNOWN": count for status, count in request_status_rows},
        }

    def import_quality_analytics(self, organization_id: str) -> dict:
        org_id = to_uuid(organization_id)
        rows = self.db.execute(select(models.ImportRow.status, func.count()).where(models.ImportRow.organization_id == org_id).group_by(models.ImportRow.status)).all()
        jobs = self.db.execute(select(models.ImportJob.import_type, models.ImportJob.status, func.count()).where(models.ImportJob.organization_id == org_id).group_by(models.ImportJob.import_type, models.ImportJob.status)).all()
        return {
            "rows_by_status": {status or "UNKNOWN": count for status, count in rows},
            "jobs": [{"import_type": import_type, "status": status, "count": count} for import_type, status, count in jobs],
        }
