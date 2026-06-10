from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from .tenancy import RequestContext, require_actor_context_value


def build_audit_event(
    *,
    context: RequestContext,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    blocked_reason: str | None = None,
) -> dict[str, Any]:
    actor_id = require_actor_context_value(context.actor_id)
    return {
        "id": str(uuid4()),
        "organization_id": context.organization_id,
        "actor_id": actor_id,
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "before": before,
        "after": after,
        "blocked_reason": blocked_reason,
        "outbound_sent": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

