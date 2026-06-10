from __future__ import annotations

from collections.abc import Generator

from app.core.tenancy import ActorContextError, RequestContext, TenantContextError, build_context
from app.db.models import core as models
from app.db.session import get_session
from app.repositories.base import to_uuid
from app.services.auth_service import AuthPrincipal, AuthService, SESSION_COOKIE_NAME, dev_header_auth_allowed

try:
    from fastapi import Depends, Header, HTTPException, Request
    from sqlalchemy.orm import Session
except ModuleNotFoundError:  # pragma: no cover
    Depends = None  # type: ignore[assignment]
    Header = None  # type: ignore[assignment]
    HTTPException = Exception  # type: ignore[assignment]
    Request = object  # type: ignore[assignment]
    Session = object  # type: ignore[assignment]


def error_payload(code: str, message: str) -> dict[str, str]:
    return {"code": code, "message": message}


def get_db() -> Generator[Session, None, None]:
    yield from get_session()


def tenant_context(
    x_organization_id: str | None = Header(default=None, alias="X-Organization-Id"),
    x_actor_id: str | None = Header(default=None, alias="X-Actor-Id"),
    x_branch_id: str | None = Header(default=None, alias="X-Branch-Id"),
) -> RequestContext:
    try:
        return build_context(organization_id=x_organization_id, actor_id=x_actor_id, branch_id=x_branch_id)
    except TenantContextError as exc:
        raise HTTPException(status_code=400, detail=error_payload(str(exc), "Missing X-Organization-Id")) from exc


def write_context(
    x_organization_id: str | None = Header(default=None, alias="X-Organization-Id"),
    x_actor_id: str | None = Header(default=None, alias="X-Actor-Id"),
    x_branch_id: str | None = Header(default=None, alias="X-Branch-Id"),
) -> RequestContext:
    try:
        return build_context(organization_id=x_organization_id, actor_id=x_actor_id, branch_id=x_branch_id, require_actor=True)
    except TenantContextError as exc:
        raise HTTPException(status_code=400, detail=error_payload(str(exc), "Missing X-Organization-Id")) from exc
    except ActorContextError as exc:
        raise HTTPException(status_code=400, detail=error_payload(str(exc), "Missing X-Actor-Id")) from exc


def principal_context(
    request: Request,
    x_organization_id: str | None = Header(default=None, alias="X-Organization-Id"),
    x_actor_id: str | None = Header(default=None, alias="X-Actor-Id"),
    x_branch_id: str | None = Header(default=None, alias="X-Branch-Id"),
    db: Session = Depends(get_db),
) -> AuthPrincipal:
    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        try:
            return AuthService(db).validate_session(cookie_token)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=error_payload(str(exc), str(exc).replace("_", " "))) from exc
    if dev_header_auth_allowed() and (x_organization_id or x_actor_id or x_branch_id):
        if not x_organization_id:
            raise HTTPException(status_code=400, detail=error_payload("tenant_context_required", "Missing X-Organization-Id"))
        if not x_actor_id:
            raise HTTPException(status_code=400, detail=error_payload("actor_context_required", "Missing X-Actor-Id"))
        user = db.get(models.User, to_uuid(x_actor_id))
        if user is None:
            raise HTTPException(status_code=403, detail=error_payload("actor_not_found", "Actor not found in tenant"))
        if str(user.organization_id or "") != x_organization_id:
            raise HTTPException(status_code=403, detail=error_payload("cross_tenant_access_blocked", "Actor does not belong to tenant"))
        if x_branch_id and user.branch_id and str(user.branch_id) != x_branch_id and user.role_name != "HQ_ADMIN":
            raise HTTPException(status_code=403, detail=error_payload("cross_branch_access_blocked", "Actor does not belong to branch"))
        user_data = {
            "id": str(user.id),
            "organization_id": str(user.organization_id) if user.organization_id else None,
            "branch_id": x_branch_id,
            "email": user.email,
            "full_name": user.full_name,
            "role_name": user.role_name,
            "status": user.status,
            "auth_status": getattr(user, "auth_status", "ACTIVE"),
        }
        return AuthPrincipal(user=user_data, session=None, auth_method="DEV_HEADER", csrf_required=False)
    raise HTTPException(status_code=401, detail=error_payload("session_required", "Session cookie is required"))


def auth_context(principal: AuthPrincipal = Depends(principal_context)) -> RequestContext:
    if not principal.organization_id:
        raise HTTPException(status_code=400, detail=error_payload("tenant_context_required", "Missing tenant context"))
    return RequestContext(
        organization_id=principal.organization_id,
        actor_id=principal.user_id,
        branch_id=principal.branch_id,
        role_name=principal.role_name,
        auth_method=principal.auth_method,
        session_id=principal.session.get("id") if principal.session else None,
    )


def auth_write_context(
    request: Request,
    principal: AuthPrincipal = Depends(principal_context),
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> RequestContext:
    if principal.csrf_required and request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        if not AuthService(db).verify_csrf_token(principal, x_csrf_token):
            raise HTTPException(status_code=403, detail=error_payload("csrf_token_invalid", "Missing or invalid CSRF token"))
    return auth_context(principal)
