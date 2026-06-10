from __future__ import annotations

from dataclasses import dataclass


class TenantContextError(ValueError):
    """Raised when a tenant-scoped operation lacks organization context."""


class ActorContextError(ValueError):
    """Raised when a write operation lacks actor context."""


@dataclass(frozen=True)
class RequestContext:
    organization_id: str
    actor_id: str | None = None
    branch_id: str | None = None
    role_name: str | None = None
    auth_method: str | None = None
    session_id: str | None = None


def require_tenant_context_value(organization_id: str | None) -> str:
    if not organization_id:
        raise TenantContextError("tenant_context_required")
    return organization_id


def require_actor_context_value(actor_id: str | None) -> str:
    if not actor_id:
        raise ActorContextError("actor_context_required")
    return actor_id


def build_context(*, organization_id: str | None, actor_id: str | None = None, branch_id: str | None = None, require_actor: bool = False) -> RequestContext:
    org = require_tenant_context_value(organization_id)
    actor = require_actor_context_value(actor_id) if require_actor else actor_id
    return RequestContext(organization_id=org, actor_id=actor, branch_id=branch_id)
