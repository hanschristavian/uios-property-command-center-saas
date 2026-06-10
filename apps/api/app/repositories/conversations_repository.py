from __future__ import annotations

from sqlalchemy import select

from app.db.models import core as models
from .base import TenantRepository, model_to_dict, to_uuid


class ConversationsRepository(TenantRepository[models.Conversation]):
    model = models.Conversation

    def list_messages(self, organization_id: str, conversation_id: str) -> list[dict]:
        stmt = select(models.Message).where(models.Message.organization_id == to_uuid(organization_id), models.Message.conversation_id == to_uuid(conversation_id)).order_by(models.Message.created_at)
        return [model_to_dict(row) for row in self.db.scalars(stmt).all()]


class MessagesRepository(TenantRepository[models.Message]):
    model = models.Message


class MessageDraftsRepository(TenantRepository[models.MessageDraft]):
    model = models.MessageDraft


class WabaEventsRepository(TenantRepository[models.WabaEvent]):
    model = models.WabaEvent

