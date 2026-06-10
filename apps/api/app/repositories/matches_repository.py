from __future__ import annotations

from sqlalchemy import delete, select

from app.db.models import core as models
from .base import TenantRepository, model_to_dict, to_uuid


class MatchesRepository(TenantRepository[models.Match]):
    model = models.Match

    def clear_for_request(self, organization_id: str, buyer_request_id: str) -> None:
        self.db.execute(delete(models.Match).where(models.Match.organization_id == to_uuid(organization_id), models.Match.buyer_request_id == to_uuid(buyer_request_id)))

    def list_explanations(self, organization_id: str, match_id: str) -> list[dict]:
        stmt = select(models.MatchExplanation).where(models.MatchExplanation.organization_id == to_uuid(organization_id), models.MatchExplanation.match_id == to_uuid(match_id))
        return [model_to_dict(row) for row in self.db.scalars(stmt).all()]

    def create_explanation(self, organization_id: str, payload: dict, *, actor_id: str | None = None, branch_id: str | None = None) -> dict:
        repo = TenantRepository[models.MatchExplanation](self.db)
        repo.model = models.MatchExplanation
        return repo.create(organization_id, payload, actor_id=actor_id, branch_id=branch_id)

