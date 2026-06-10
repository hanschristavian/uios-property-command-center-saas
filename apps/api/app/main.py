from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import BRANCH_ADMIN_ROLES, SUPER_ADMIN_ROLES
from app.core.tenancy import ActorContextError, RequestContext, TenantContextError, build_context
from app.db.models import core as models
from app.dependencies import auth_context, auth_write_context, error_payload, get_db, tenant_context, write_context
from app.repositories.audit_logs_repository import AuditLogsRepository
from app.repositories.base import model_to_dict, to_uuid
from app.repositories.branches_repository import BranchesRepository
from app.repositories.buyer_requests_repository import BuyerRequestsRepository
from app.repositories.contacts_repository import ContactsRepository
from app.repositories.conversations_repository import ConversationsRepository, MessageDraftsRepository, MessagesRepository, WabaEventsRepository
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.imports_repository import ImportFilesRepository, ImportJobsRepository, ImportRowsRepository
from app.repositories.leads_repository import LeadsRepository
from app.repositories.listings_repository import ListingsRepository
from app.repositories.matches_repository import MatchesRepository
from app.repositories.organizations_repository import OrganizationRepository
from app.repositories.sold_comps_repository import SoldCompsRepository, ValueChecksRepository
from app.repositories.tasks_repository import TasksRepository
from app.repositories.users_repository import UserRepository
from app.services.agent_action_service import AgentActionService
from app.services.auth_email_service import AuthEmailService
from app.services.auth_rate_limit_service import AuthRateLimitService
from app.services.auth_service import AuthService, SESSION_COOKIE_NAME, dev_header_auth_allowed, hash_password, secure_cookie_required, verify_password
from app.services.lead_routing_service import LeadRoutingService
from app.services.performance_metrics_service import PerformanceMetricsService
from app.services.session_service import SessionService
from app.services.subscription_service import SubscriptionService
from app.services.waba_config_service import WabaBranchConfigService


app = FastAPI(title=settings.app_name, version=settings.app_version)


def _not_found(entity: str) -> None:
    raise HTTPException(status_code=404, detail=error_payload(f"{entity}_not_found", f"{entity} not found"))


def _blocked(code: str, message: str, status_code: int = 400) -> None:
    raise HTTPException(status_code=status_code, detail=error_payload(code, message))


def _audit(db: Session, ctx: RequestContext, *, action: str, entity_type: str, entity_id: str | None = None, before: dict | None = None, after: dict | None = None, blocked_reason: str | None = None) -> dict:
    return AuditLogsRepository(db).create_event(
        ctx.organization_id,
        actor_id=ctx.actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before=before,
        after=after,
        blocked_reason=blocked_reason,
    )


def _response_with_commit(db: Session, data: Any, audit: dict | None = None) -> dict[str, Any]:
    db.commit()
    payload = {"data": data}
    if audit is not None:
        payload["audit"] = audit
    return payload


def _platform_admin(db: Session, platform_admin_id: str | None, request: Request | None = None, csrf_token: str | None = None, *, unsafe: bool = False) -> dict[str, Any]:
    if request is not None:
        cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
        if cookie_token:
            try:
                principal = AuthService(db).validate_session(cookie_token)
                AuthService(db).require_platform_admin_context(principal)
                if unsafe and not AuthService(db).verify_csrf_token(principal, csrf_token):
                    _blocked("csrf_token_invalid", "Missing or invalid CSRF token", 403)
                return {
                    "id": principal.user_id,
                    "email": principal.user.get("email"),
                    "full_name": principal.user.get("full_name"),
                    "role_name": principal.role_name,
                    "status": principal.user.get("status"),
                    "auth_method": principal.auth_method,
                }
            except PermissionError as exc:
                _blocked(str(exc), str(exc).replace("_", " "), 403)
    if not dev_header_auth_allowed():
        _blocked("session_required", "Production super-admin routes require session auth", 401)
    if not platform_admin_id:
        _blocked("platform_admin_context_required", "Missing X-Platform-Admin-Id", 403)
    row = db.scalars(
        select(models.PlatformAdmin).where(models.PlatformAdmin.id == to_uuid(platform_admin_id), models.PlatformAdmin.status == "ACTIVE")
    ).first()
    if row is None:
        _blocked("platform_admin_not_authorized", "Platform admin is not active or does not exist", 403)
    return model_to_dict(row)


def _cookie_kwargs(max_age: int | None = None) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "key": SESSION_COOKIE_NAME,
        "httponly": True,
        "samesite": "lax",
        "secure": secure_cookie_required(),
        "path": "/",
    }
    if max_age is not None:
        kwargs["max_age"] = max_age
    return kwargs


def _platform_audit(db: Session, organization_id: str, platform_admin_id: str, *, action: str, entity_type: str, entity_id: str | None = None, after: dict | None = None, before: dict | None = None) -> dict:
    return AuditLogsRepository(db).create_event(
        organization_id,
        actor_id=None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before=before,
        after=(after or {}) | {"platform_admin_id": platform_admin_id},
    )


def _require_branch_admin(ctx: RequestContext, db: Session) -> dict[str, Any]:
    if not ctx.actor_id:
        _blocked("actor_context_required", "Missing X-Actor-Id", 400)
    row = UserRepository(db).get(ctx.organization_id, ctx.actor_id)
    if row is None:
        _blocked("actor_not_found", "Actor not found in tenant", 403)
    if row.get("role_name") not in BRANCH_ADMIN_ROLES:
        _blocked("branch_admin_required", "Branch admin role required", 403)
    if ctx.branch_id and row.get("branch_id") and row.get("branch_id") != ctx.branch_id and row.get("role_name") != "HQ_ADMIN":
        _blocked("cross_branch_admin_blocked", "Branch admin cannot manage another branch", 403)
    return row


def _service_error(exc: Exception) -> None:
    code = str(exc) or exc.__class__.__name__
    status_code = 403 if isinstance(exc, PermissionError) else 400
    raise HTTPException(status_code=status_code, detail=error_payload(code, code.replace("_", " "))) from exc


def _source_hash(payload: Any) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _raw_text(raw: Any) -> str:
    if isinstance(raw, str):
        return raw
    if isinstance(raw, dict):
        for key in ("raw_post_text", "raw_inbound_text", "raw_text", "text", "body", "message"):
            value = raw.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return ""
    return str(raw or "").strip()


def _raw_dict(raw: Any) -> dict[str, Any]:
    return dict(raw) if isinstance(raw, dict) else {}


def _source_meta(raw: Any, *, import_type: str, import_batch_id: str) -> dict[str, Any]:
    row = _raw_dict(raw)
    text = _raw_text(raw)
    row_hash = _source_hash({"import_type": import_type, "raw": row or text})
    source_message_key = row.get("source_message_key") or row.get("message_key") or f"{import_type}:{row_hash[:16]}"
    return {
        "source_message_key": source_message_key,
        "source_chat": row.get("source_chat") or row.get("chat") or row.get("group_name"),
        "source_sender": row.get("source_sender") or row.get("sender"),
        "source_timestamp": row.get("source_timestamp") or row.get("message_timestamp") or row.get("timestamp"),
        "import_batch_id": row.get("import_batch_id") or import_batch_id,
        "source_hash": row.get("source_hash") or row_hash,
        "source_confidence": row.get("source_confidence"),
    }


def _source_keys(raw: Any, *, import_type: str, import_batch_id: str, normalized: dict[str, Any], raw_text_key: str = "raw_post_text") -> dict[str, Any]:
    row = _raw_dict(raw)
    meta = _source_meta(raw, import_type=import_type, import_batch_id=import_batch_id)
    text = _raw_text(raw)
    if text:
        meta[raw_text_key] = text
    if not meta.get("source_confidence") and normalized.get("confidence"):
        meta["source_confidence"] = normalized.get("confidence")
    if import_type == "listings":
        meta["duplicate_group_key"] = row.get("duplicate_group_key") or row.get("repost_group_key") or meta["source_message_key"]
        meta["repost_group_key"] = row.get("repost_group_key") or meta["duplicate_group_key"]
        meta["sold_suppression_key"] = row.get("sold_suppression_key") or row.get("suppression_key") or f"message:{meta['source_message_key']}"
    if import_type == "buyer-requests":
        meta["duplicate_group_key"] = row.get("duplicate_group_key") or meta["source_message_key"]
    if import_type == "sold-comps":
        area = normalized.get("area") or ""
        price = normalized.get("sold_price") or ""
        meta["sold_comp_fingerprint"] = row.get("sold_comp_fingerprint") or _source_hash(
            {"area": area, "sold_price": price, "source_message_key": meta["source_message_key"]}
        )[:32]
        meta["source_listing_id"] = row.get("source_listing_id")
        meta["source_listing_message_key"] = row.get("source_listing_message_key") or row.get("listing_source_message_key")
        meta["evidence_type"] = row.get("evidence_type") or "broker_group_sold_evidence_unverified"
        meta["valuation_disclaimer_ack"] = bool(row.get("valuation_disclaimer_ack", False))
    return {key: value for key, value in meta.items() if value is not None}


def _request_type(value: Any) -> str:
    normalized = str(value or "").strip().upper()
    if normalized in {"BUYER", "BUY", "SALE"}:
        return "BUYER"
    if normalized in {"RENTER", "RENT", "SEWA"}:
        return "RENTER"
    return "UNKNOWN"


def _list_safe(row: dict[str, Any]) -> dict[str, Any]:
    payload = dict(row)
    for field in ("raw_post_text", "raw_inbound_text"):
        raw = payload.pop(field, None)
        payload[f"has_{field}"] = bool(raw)
    return payload


def _list_safe_many(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [_list_safe(row) for row in rows]


def _normalize_import_payload(payload: dict[str, Any], import_type: str) -> list[Any]:
    if isinstance(payload.get("rows"), list):
        return payload["rows"]
    if isinstance(payload.get("text"), str):
        lines = [line.strip() for line in payload["text"].splitlines() if line.strip()]
        if import_type == "listings":
            return lines
        return [{"raw_text": line} for line in lines]
    if isinstance(payload.get("items"), list):
        return payload["items"]
    return []


def _lead_phone(row: dict[str, Any]) -> str | None:
    value = row.get("normalized_phone") or row.get("phone") or row.get("whatsapp")
    if not value:
        return None
    digits = "".join(character for character in str(value) if character.isdigit())
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    return digits or None


def _preview_row(import_type: str, raw: Any, *, existing_phones: set[str], seen_phones: set[str], import_batch_id: str) -> dict[str, Any]:
    from property_core.buyer_request_parser import parse_buyer_request_text
    from property_core.listing_parser import parse_listing_text

    warnings: list[str] = []
    normalized: dict[str, Any]
    source_text = _raw_text(raw)
    if import_type == "listings":
        structured_listing = isinstance(raw, dict) and all(raw.get(field) for field in ("title", "area", "price", "property_type"))
        if isinstance(raw, str) or (isinstance(raw, dict) and source_text and not structured_listing):
            parsed = parse_listing_text(source_text)
            normalized = {
                "title": parsed.title or "Imported listing",
                "area": parsed.area,
                "price": parsed.price,
                "property_type": parsed.property_type or "house",
                "land_size": parsed.land_size,
                "building_size": parsed.building_size,
                "bedrooms": parsed.bedrooms,
                "bathrooms": parsed.bathrooms,
                "status": "ACTIVE",
                "source": "import",
                "source_confidence": parsed.confidence,
            }
            warnings.extend(parsed.warnings)
        else:
            normalized = dict(raw) if isinstance(raw, dict) else {}
        normalized |= _source_keys(raw, import_type=import_type, import_batch_id=import_batch_id, normalized=normalized)
        required = ["title", "area", "price", "property_type"]
    elif import_type == "buyer-requests":
        structured_request = isinstance(raw, dict) and bool(raw.get("preferred_area") and (raw.get("budget_max") or raw.get("budget_min")))
        if isinstance(raw, str) or (isinstance(raw, dict) and source_text and not structured_request):
            parsed = parse_buyer_request_text(source_text)
            normalized = {
                "preferred_area": parsed.preferred_area,
                "budget_min": parsed.budget_min,
                "budget_max": parsed.budget_max,
                "property_type": parsed.property_type,
                "timeline": parsed.timeline,
                "financing": parsed.financing,
                "request_type": _request_type(parsed.request_type),
                "status": "OPEN",
                "source": "import",
                "source_confidence": parsed.confidence,
            }
            warnings.extend(parsed.warnings)
        else:
            normalized = dict(raw) if isinstance(raw, dict) else {}
            normalized["request_type"] = _request_type(normalized.get("request_type"))
        normalized |= _source_keys(raw, import_type=import_type, import_batch_id=import_batch_id, normalized=normalized)
        required = ["preferred_area", "budget_max"]
    elif import_type == "leads":
        structured_lead = isinstance(raw, dict) and bool(raw.get("display_name"))
        if isinstance(raw, str) or (isinstance(raw, dict) and source_text and not structured_lead):
            from property_core.buyer_request_parser import parse_buyer_request_text

            raw_text = source_text
            parsed = parse_buyer_request_text(raw_text)
            normalized = {
                "display_name": (raw.get("display_name") if isinstance(raw, dict) else None) or "Imported Lead",
                "normalized_phone": _lead_phone(raw) if isinstance(raw, dict) else None,
                "source": "import",
                "status": "HOT" if parsed.budget_max and parsed.preferred_area else "WARM",
                "score": 80 if parsed.budget_max and parsed.preferred_area else 40,
                "next_action_at": datetime.now(timezone.utc).isoformat(),
                "notes": json.dumps({"raw_text": raw_text, "parsed_request": parsed.as_dict()}, ensure_ascii=False),
                "source_confidence": parsed.confidence,
            }
            warnings.extend(parsed.warnings)
        else:
            normalized = dict(raw) if isinstance(raw, dict) else {"display_name": str(raw), "normalized_phone": None}
        normalized |= _source_keys(raw, import_type=import_type, import_batch_id=import_batch_id, normalized=normalized, raw_text_key="raw_inbound_text")
        phone = _lead_phone(normalized)
        if phone:
            normalized["normalized_phone"] = phone
        required = ["display_name"]
        if phone and (phone in existing_phones or phone in seen_phones):
            return {"normalized": normalized, "status": "DUPLICATE", "warnings": ["duplicate_phone"], "source_evidence": raw}
        if phone:
            seen_phones.add(phone)
    elif import_type == "sold-comps":
        structured_sold = isinstance(raw, dict) and bool(raw.get("area") and (raw.get("sold_price") or raw.get("price")))
        if isinstance(raw, str) or (isinstance(raw, dict) and source_text and not structured_sold):
            parsed = parse_listing_text(source_text)
            normalized = {
                "area": parsed.area,
                "sold_price": parsed.price,
                "property_type": parsed.property_type,
                "land_size": parsed.land_size,
                "building_size": parsed.building_size,
                "confidence": "IMPORTED_TEXT",
                "source_confidence": parsed.confidence,
            }
            warnings.extend(parsed.warnings)
        else:
            normalized = dict(raw) if isinstance(raw, dict) else {}
        if "sold_price" not in normalized and normalized.get("price"):
            normalized["sold_price"] = normalized["price"]
        normalized |= _source_keys(raw, import_type=import_type, import_batch_id=import_batch_id, normalized=normalized)
        required = ["area", "sold_price"]
    else:
        return {"normalized": {}, "status": "REJECTED", "warnings": ["unsupported_import_type"], "source_evidence": raw}

    missing = [field for field in required if not normalized.get(field)]
    if missing:
        return {"normalized": normalized, "status": "REJECTED", "warnings": warnings + [f"missing_{field}" for field in missing], "source_evidence": raw}
    status = "WARNING" if warnings else "VALID"
    return {"normalized": normalized, "status": status, "warnings": warnings, "source_evidence": raw}


def _commit_import_row(import_type: str, normalized: dict[str, Any], ctx: RequestContext, db: Session) -> dict[str, Any]:
    if import_type == "listings":
        return ListingsRepository(db).create(ctx.organization_id, normalized, actor_id=ctx.actor_id, branch_id=ctx.branch_id)
    if import_type == "buyer-requests":
        return BuyerRequestsRepository(db).create(ctx.organization_id, normalized, actor_id=ctx.actor_id, branch_id=ctx.branch_id)
    if import_type == "sold-comps":
        return SoldCompsRepository(db).create(ctx.organization_id, normalized, actor_id=ctx.actor_id, branch_id=ctx.branch_id)
    if import_type == "leads":
        phone = _lead_phone(normalized)
        source_payload = {
            "source_message_key": normalized.get("source_message_key"),
            "source_chat": normalized.get("source_chat"),
            "raw_inbound_text": normalized.get("raw_inbound_text"),
            "source_hash": normalized.get("source_hash"),
            "import_batch_id": normalized.get("import_batch_id"),
            "source_confidence": normalized.get("source_confidence"),
        }
        contact = ContactsRepository(db).create(
            ctx.organization_id,
            {"display_name": normalized.get("display_name"), "normalized_phone": phone, "source": normalized.get("source") or "import", "notes": normalized.get("notes")} | source_payload,
            actor_id=ctx.actor_id,
            branch_id=ctx.branch_id,
        )
        lead = LeadsRepository(db).create(
            ctx.organization_id,
            {
                "contact_id": contact["id"],
                "lifecycle_stage": normalized.get("lifecycle_stage") or "NEW",
                "status": normalized.get("status") or "WARM",
                "score": normalized.get("score") or 0,
                "next_action_at": normalized.get("next_action_at"),
                "notes": normalized.get("notes"),
            }
            | source_payload,
            actor_id=ctx.actor_id,
            branch_id=ctx.branch_id,
        )
        return {"contact": contact, "lead": lead}
    raise HTTPException(status_code=400, detail=error_payload("unsupported_import_type", "Unsupported import type"))


def _create(db: Session, ctx: RequestContext, repo: Any, table: str, payload: dict[str, Any], action: str) -> dict[str, Any]:
    row = repo.create(ctx.organization_id, payload, actor_id=ctx.actor_id, branch_id=ctx.branch_id)
    audit = _audit(db, ctx, action=action, entity_type=table, entity_id=row["id"], after=row)
    return _response_with_commit(db, row, audit)


def _update(db: Session, ctx: RequestContext, repo: Any, table: str, item_id: str, payload: dict[str, Any], action: str) -> dict[str, Any]:
    before, after = repo.update(ctx.organization_id, item_id, payload, actor_id=ctx.actor_id)
    if after is None:
        _not_found(table)
    audit = _audit(db, ctx, action=action, entity_type=table, entity_id=item_id, before=before, after=after)
    return _response_with_commit(db, after, audit)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"ok": True, "service": "uios-property-api", "version": settings.app_version, "outbound_enabled": False}


@app.get("/version")
def version() -> dict[str, str]:
    return {"version": settings.app_version, "environment": settings.app_env}


@app.post("/auth/login")
def auth_login(
    payload: dict[str, Any],
    response: Response,
    request: Request,
    user_agent: str | None = Header(default=None, alias="User-Agent"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    service = AuthService(db)
    rate_limit = AuthRateLimitService(db)
    email = str(payload.get("email") or "").strip().lower()
    ip_address = request.client.host if request.client else None
    decision = rate_limit.check_login_allowed(email=email, ip_address=ip_address, organization_id=payload.get("organization_id"))
    if not decision.allowed:
        service._login_event(payload.get("organization_id"), payload.get("branch_id"), None, email, "LOGIN_FAILED", decision.reason or "login_rate_limited", payload.get("device_fingerprint"), user_agent, ip_address)
        db.commit()
        _blocked(decision.reason or "login_rate_limited", "Too many login attempts. Try again later.", 429)
    try:
        result = service.authenticate_email_password(
            email=email,
            password=payload.get("password") or "",
            organization_id=payload.get("organization_id"),
            branch_id=payload.get("branch_id"),
            device_fingerprint=payload.get("device_fingerprint"),
            user_agent=user_agent,
            ip_address=ip_address,
            defer_mfa=True,
        )
    except PermissionError as exc:
        if str(exc) in {"user_locked", "user_not_active"}:
            rate_limit.record_login_attempt(email=email, ip_address=ip_address, device_fingerprint=payload.get("device_fingerprint"), organization_id=payload.get("organization_id"))
        db.commit()
        _blocked(str(exc), str(exc).replace("_", " "), 403)
    except Exception as exc:
        rate_limit.record_login_attempt(email=email, ip_address=ip_address, device_fingerprint=payload.get("device_fingerprint"), organization_id=payload.get("organization_id"))
        db.commit()
        _blocked(str(exc), str(exc).replace("_", " "), 401)
    db.commit()
    if result.get("mfa_required"):
        return {
            "data": {
                "mfa_required": True,
                "mfa_challenge_token": result["mfa_challenge_token"],
                "mfa_challenge": result["mfa_challenge"],
                "user": result["user"],
                "display_once_only": True,
            }
        }
    response.set_cookie(value=result["session_token"], **_cookie_kwargs(result["max_age"]))
    return {"data": {"user": result["user"], "session": result["session"], "csrf_token": result["csrf_token"], "session_cookie": "httponly"}}


@app.post("/auth/mfa/verify-login")
def auth_mfa_verify_login(
    payload: dict[str, Any],
    response: Response,
    request: Request,
    user_agent: str | None = Header(default=None, alias="User-Agent"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        result = AuthService(db).verify_mfa_login(
            challenge_token=payload.get("challenge_token") or payload.get("mfa_challenge_token") or "",
            code=payload.get("code"),
            recovery_code=payload.get("recovery_code"),
            branch_id=payload.get("branch_id"),
            device_fingerprint=payload.get("device_fingerprint"),
            user_agent=user_agent,
            ip_address=request.client.host if request.client else None,
        )
    except PermissionError as exc:
        db.commit()
        _blocked(str(exc), str(exc).replace("_", " "), 403)
    except Exception as exc:
        db.rollback()
        _service_error(exc)
    response.set_cookie(value=result["session_token"], **_cookie_kwargs(result["max_age"]))
    db.commit()
    return {"data": {"user": result["user"], "session": result["session"], "csrf_token": result["csrf_token"], "session_cookie": "httponly"}}


@app.post("/auth/logout")
def auth_logout(
    request: Request,
    response: Response,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    try:
        principal = AuthService(db).validate_session(token)
        if not AuthService(db).verify_csrf_token(principal, x_csrf_token):
            _blocked("csrf_token_invalid", "Missing or invalid CSRF token", 403)
        result = AuthService(db).revoke_session(token, reason="logout")
    except PermissionError as exc:
        _blocked(str(exc), str(exc).replace("_", " "), 401)
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    db.commit()
    return {"data": {"logged_out": True, "session": result["after"]}}


@app.get("/auth/session")
def auth_session(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        principal = AuthService(db).validate_session(request.cookies.get(SESSION_COOKIE_NAME))
    except PermissionError as exc:
        _blocked(str(exc), str(exc).replace("_", " "), 401)
    db.commit()
    return {"data": {"user": principal.user, "session": principal.session, "auth_method": principal.auth_method}}


@app.get("/auth/csrf")
def auth_csrf(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        token = AuthService(db).create_csrf_token(request.cookies.get(SESSION_COOKIE_NAME))
    except PermissionError as exc:
        _blocked(str(exc), str(exc).replace("_", " "), 401)
    db.commit()
    return {"data": {"csrf_token": token}}


@app.get("/auth/mfa/status")
def auth_mfa_status(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        principal = AuthService(db).validate_session(request.cookies.get(SESSION_COOKIE_NAME))
        status = AuthService(db).get_mfa_status(principal)
    except PermissionError as exc:
        _blocked(str(exc), str(exc).replace("_", " "), 401)
    db.commit()
    return {"data": status}


@app.post("/auth/mfa/setup/start")
def auth_mfa_setup_start(
    request: Request,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        service = AuthService(db)
        principal = service.validate_session(request.cookies.get(SESSION_COOKIE_NAME))
        if not service.verify_csrf_token(principal, x_csrf_token):
            _blocked("csrf_token_invalid", "Missing or invalid CSRF token", 403)
        result = service.start_mfa_setup(principal)
    except PermissionError as exc:
        db.commit()
        _blocked(str(exc), str(exc).replace("_", " "), 403)
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        _service_error(exc)
    db.commit()
    return {"data": result}


@app.post("/auth/mfa/setup/confirm")
def auth_mfa_setup_confirm(
    payload: dict[str, Any],
    request: Request,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        service = AuthService(db)
        principal = service.validate_session(request.cookies.get(SESSION_COOKIE_NAME))
        if not service.verify_csrf_token(principal, x_csrf_token):
            _blocked("csrf_token_invalid", "Missing or invalid CSRF token", 403)
        result = service.confirm_mfa_setup(principal, code=payload.get("code") or "")
    except PermissionError as exc:
        db.commit()
        _blocked(str(exc), str(exc).replace("_", " "), 403)
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        _service_error(exc)
    db.commit()
    return {"data": result}


@app.post("/auth/mfa/disable")
def auth_mfa_disable(
    payload: dict[str, Any],
    request: Request,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        service = AuthService(db)
        principal = service.validate_session(request.cookies.get(SESSION_COOKIE_NAME))
        if not service.verify_csrf_token(principal, x_csrf_token):
            _blocked("csrf_token_invalid", "Missing or invalid CSRF token", 403)
        result = service.disable_mfa(principal, code=payload.get("code"), recovery_code=payload.get("recovery_code"))
    except PermissionError as exc:
        db.commit()
        _blocked(str(exc), str(exc).replace("_", " "), 403)
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        _service_error(exc)
    db.commit()
    return {"data": result}


@app.post("/auth/request-password-reset")
def auth_request_password_reset(
    payload: dict[str, Any],
    request: Request,
    user_agent: str | None = Header(default=None, alias="User-Agent"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    email = str(payload.get("email") or "").strip().lower()
    ip_address = request.client.host if request.client else None
    device_fingerprint = payload.get("device_fingerprint")
    generic = {
        "accepted": True,
        "message": "If the account exists and recovery is allowed, password reset instructions will be prepared.",
        "email_delivery_configured": False,
        "manual_token_mode": dev_header_auth_allowed(),
    }
    rate_limit = AuthRateLimitService(db)
    decision = rate_limit.check_password_reset_allowed(email=email, ip_address=ip_address)
    if not decision.allowed:
        db.commit()
        return {"data": generic | {"manual_token_available": False}}
    user = db.scalars(select(models.User).where(models.User.email == email)).first()
    rate_limit.record_password_reset_request(email=email, ip_address=ip_address, device_fingerprint=device_fingerprint, organization_id=str(user.organization_id) if user and user.organization_id else None, user_id=str(user.id) if user else None)
    response_payload = generic | {"manual_token_available": False}
    if user is not None and user.status != "DISABLED":
        token_result = AuthService(db).create_password_reset_token(user=user, ip_address=ip_address, device_fingerprint=device_fingerprint)
        email_result = AuthEmailService(db).create_password_reset_event(user=user, token_record=token_result["token_record"])
        response_payload |= {
            "email_delivery_configured": email_result.delivery_configured,
            "email_delivery_status": email_result.event.get("status"),
            "auth_email_event": email_result.event,
        }
        if email_result.manual_token_available:
            response_payload |= {"dev_reset_token": token_result["token"], "manual_token_available": True, "display_once_only": True}
        else:
            response_payload |= {"blocked_reason": email_result.blocked_reason or "email_not_configured"}
    elif not dev_header_auth_allowed():
        response_payload |= {"blocked_reason": "email_not_configured"}
    db.commit()
    return {"data": response_payload}


@app.post("/auth/confirm-password-reset")
def auth_confirm_password_reset(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        result = AuthService(db).confirm_password_reset(token=payload.get("token") or "", new_password=payload.get("new_password") or "")
    except PermissionError as exc:
        db.commit()
        _blocked(str(exc), str(exc).replace("_", " "), 403)
    except Exception as exc:
        db.rollback()
        _service_error(exc)
    db.commit()
    return {"data": {"changed": True, "user": result["user"], "revoked_sessions": result["revoked_sessions"]}}


@app.post("/auth/dev-create-user-password")
def auth_dev_create_user_password(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    if not dev_header_auth_allowed():
        _blocked("dev_password_setup_disabled", "Dev password setup is disabled outside local/dev/test", 403)
    try:
        user = AuthService(db).create_user_with_password(payload, actor_id=payload.get("actor_id"))
    except Exception as exc:
        _service_error(exc)
    db.commit()
    return {"data": user | {"password_hash_stored": True}}


@app.post("/auth/change-password")
def auth_change_password(
    payload: dict[str, Any],
    request: Request,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        principal = AuthService(db).validate_session(request.cookies.get(SESSION_COOKIE_NAME))
        if not AuthService(db).verify_csrf_token(principal, x_csrf_token):
            _blocked("csrf_token_invalid", "Missing or invalid CSRF token", 403)
        user = db.get(models.User, to_uuid(principal.user_id))
        if user is None:
            _blocked("user_not_found", "User not found", 404)
        if not verify_password(payload.get("current_password") or "", user.password_hash):
            _blocked("invalid_credentials", "Invalid current password", 401)
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        _blocked(str(exc), str(exc).replace("_", " "), 401)
    user.password_hash = hash_password(payload.get("new_password") or "")
    user.password_set_at = datetime.now(timezone.utc)
    AuditLogsRepository(db).create_event(
        str(user.organization_id),
        actor_id=str(user.id),
        action="auth.password_changed",
        entity_type="user",
        entity_id=str(user.id),
        after={"user_id": str(user.id), "password_hash_stored": True},
    )
    db.flush()
    db.commit()
    return {"data": {"changed": True}}


@app.post("/auth/dev-login")
def dev_login(payload: dict[str, Any] | None = None, user_agent: str | None = Header(default=None, alias="User-Agent"), db: Session = Depends(get_db)) -> dict[str, Any]:
    if not settings.dev_auth_enabled:
        raise HTTPException(status_code=403, detail=error_payload("dev_auth_disabled", "Dev auth is disabled"))
    payload = payload or {}
    organization_id = payload.get("organization_id") or settings.default_dev_org_id
    actor_id = payload.get("actor_id") or payload.get("user_id") or settings.default_dev_actor_id
    branch_id = payload.get("branch_id")
    result = {"organization_id": organization_id, "actor_id": actor_id, "branch_id": branch_id, "token_type": "dev-header"}
    try:
        session = SessionService(db).create_session(
            organization_id=organization_id,
            user_id=actor_id,
            branch_id=branch_id,
            email=payload.get("email"),
            device_fingerprint=payload.get("device_fingerprint") or "dev-device",
            user_agent=user_agent,
            ip_address=payload.get("ip_address") or "127.0.0.1",
        )
        db.commit()
        return result | {"session": session}
    except Exception as exc:
        db.rollback()
        return result | {"session_blocked_reason": str(exc), "session_required_for_dev": False}


@app.get("/auth/me")
def me(ctx: RequestContext = Depends(tenant_context)) -> dict[str, Any]:
    return {"organization_id": ctx.organization_id, "actor_id": ctx.actor_id, "branch_id": ctx.branch_id}


@app.get("/sessions/me")
def sessions_me(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": SessionService(db).active_session_for_user(ctx.organization_id, ctx.actor_id or "")}


@app.get("/admin/branch/sessions")
def admin_branch_sessions(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    return {"data": SessionService(db).active_sessions_for_branch(ctx.organization_id, ctx.branch_id)}


@app.post("/admin/users/{user_id}/force-logout")
def admin_force_logout(user_id: str, payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    try:
        result = SessionService(db).force_logout_user(ctx.organization_id, ctx.branch_id, user_id, actor_id=ctx.actor_id or "", reason=(payload or {}).get("reason") or "branch_admin_force_logout")
    except Exception as exc:
        _service_error(exc)
    audit = _audit(db, ctx, action="session.force_logout", entity_type="user_session", after=result)
    return _response_with_commit(db, result, audit)


@app.get("/organizations/current")
def organization(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = OrganizationRepository(db).get_current(ctx.organization_id)
    if row is None:
        _not_found("organization")
    return {"data": row}


@app.get("/branches")
def branches(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": BranchesRepository(db).list(ctx.organization_id)}


@app.get("/branches/{branch_id}")
def branch(branch_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = BranchesRepository(db).get(ctx.organization_id, branch_id)
    if row is None:
        _not_found("branch")
    return {"data": row}


@app.get("/users")
def users(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": UserRepository(db).list(ctx.organization_id)}


@app.get("/agents")
def agents(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": UserRepository(db).list(ctx.organization_id, agents_only=True)}


@app.get("/super-admin/organizations")
def super_admin_organizations(request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), db: Session = Depends(get_db)) -> dict[str, Any]:
    _platform_admin(db, x_platform_admin_id, request)
    rows = [model_to_dict(row) for row in db.scalars(select(models.Organization).order_by(models.Organization.created_at.desc())).all()]
    return {"data": rows}


@app.post("/super-admin/organizations")
def super_admin_create_organization(payload: dict[str, Any], request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"), db: Session = Depends(get_db)) -> dict[str, Any]:
    admin = _platform_admin(db, x_platform_admin_id, request, x_csrf_token, unsafe=True)
    row = OrganizationRepository(db).create({"name": payload.get("name"), "slug": payload.get("slug"), "status": payload.get("status") or "ACTIVE"})
    audit = _platform_audit(db, row["id"], admin["id"], action="platform.organization.created", entity_type="organization", entity_id=row["id"], after=row)
    return _response_with_commit(db, row, audit)


@app.get("/super-admin/organizations/{organization_id}")
def super_admin_organization_detail(organization_id: str, request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), db: Session = Depends(get_db)) -> dict[str, Any]:
    _platform_admin(db, x_platform_admin_id, request)
    row = OrganizationRepository(db).get_current(organization_id)
    if row is None:
        _not_found("organization")
    return {"data": row}


@app.get("/super-admin/branches")
def super_admin_branches(request: Request, organization_id: str | None = None, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), db: Session = Depends(get_db)) -> dict[str, Any]:
    _platform_admin(db, x_platform_admin_id, request)
    stmt = select(models.Branch).order_by(models.Branch.created_at.desc())
    if organization_id:
        stmt = stmt.where(models.Branch.organization_id == to_uuid(organization_id))
    return {"data": [model_to_dict(row) for row in db.scalars(stmt).all()]}


@app.post("/super-admin/branches")
def super_admin_create_branch(payload: dict[str, Any], request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"), db: Session = Depends(get_db)) -> dict[str, Any]:
    admin = _platform_admin(db, x_platform_admin_id, request, x_csrf_token, unsafe=True)
    organization_id = payload.get("organization_id")
    if not organization_id:
        _blocked("organization_id_required", "organization_id is required")
    row = BranchesRepository(db).create(organization_id, payload, actor_id=None, branch_id=payload.get("branch_id"))
    audit = _platform_audit(db, organization_id, admin["id"], action="platform.branch.created", entity_type="branch", entity_id=row["id"], after=row)
    return _response_with_commit(db, row, audit)


@app.get("/super-admin/subscriptions")
def super_admin_subscriptions(request: Request, organization_id: str | None = None, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), db: Session = Depends(get_db)) -> dict[str, Any]:
    _platform_admin(db, x_platform_admin_id, request)
    stmt = select(models.Subscription).order_by(models.Subscription.created_at.desc())
    if organization_id:
        stmt = stmt.where(models.Subscription.organization_id == to_uuid(organization_id))
    return {"data": [model_to_dict(row) for row in db.scalars(stmt).all()]}


@app.post("/super-admin/subscriptions")
def super_admin_create_subscription(payload: dict[str, Any], request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"), db: Session = Depends(get_db)) -> dict[str, Any]:
    admin = _platform_admin(db, x_platform_admin_id, request, x_csrf_token, unsafe=True)
    try:
        row = SubscriptionService(db).create_subscription(payload, platform_admin_id=admin["id"])
    except Exception as exc:
        _service_error(exc)
    return _response_with_commit(db, row)


@app.patch("/super-admin/subscriptions/{subscription_id}")
def super_admin_update_subscription(subscription_id: str, payload: dict[str, Any], request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"), db: Session = Depends(get_db)) -> dict[str, Any]:
    admin = _platform_admin(db, x_platform_admin_id, request, x_csrf_token, unsafe=True)
    organization_id = payload.get("organization_id")
    if not organization_id:
        row = db.get(models.Subscription, to_uuid(subscription_id))
        if row is None:
            _not_found("subscription")
        organization_id = str(row.organization_id)
    try:
        if payload.get("status") == "SUSPENDED":
            updated = SubscriptionService(db).suspend_subscription(organization_id, subscription_id, platform_admin_id=admin["id"])
        elif payload.get("status") in {"ACTIVE", "TRIAL"}:
            updated = SubscriptionService(db).reactivate_subscription(organization_id, subscription_id, platform_admin_id=admin["id"])
        else:
            row = db.get(models.Subscription, to_uuid(subscription_id))
            if row is None or str(row.organization_id) != organization_id:
                _not_found("subscription")
            before = model_to_dict(row)
            for key in ("agent_seat_limit", "branch_limit", "renews_at", "metadata"):
                if key in payload:
                    setattr(row, "metadata_json" if key == "metadata" else key, payload[key])
            db.flush()
            updated = model_to_dict(row)
            _platform_audit(db, organization_id, admin["id"], action="subscription.updated", entity_type="subscription", entity_id=subscription_id, before=before, after=updated)
    except Exception as exc:
        _service_error(exc)
    return _response_with_commit(db, updated)


@app.get("/super-admin/usage")
def super_admin_usage(request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), db: Session = Depends(get_db)) -> dict[str, Any]:
    _platform_admin(db, x_platform_admin_id, request)
    orgs = int(db.scalar(select(func.count(models.Organization.id))) or 0)  # type: ignore[name-defined]
    branches_count = int(db.scalar(select(func.count(models.Branch.id))) or 0)  # type: ignore[name-defined]
    active_seats = int(db.scalar(select(func.count(models.AgentSeatAssignment.id)).where(models.AgentSeatAssignment.status == "ACTIVE")) or 0)  # type: ignore[name-defined]
    return {"data": {"organizations": orgs, "branches": branches_count, "active_agent_seats": active_seats}}


@app.get("/super-admin/health")
def super_admin_health(request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), db: Session = Depends(get_db)) -> dict[str, Any]:
    _platform_admin(db, x_platform_admin_id, request)
    return {"data": {"ok": True, "outbound_enabled": False, "tenant_health": super_admin_usage(request=request, x_platform_admin_id=x_platform_admin_id, db=db)["data"]}}


@app.post("/super-admin/support-access/start")
def super_admin_support_access_start(payload: dict[str, Any], request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"), db: Session = Depends(get_db)) -> dict[str, Any]:
    admin = _platform_admin(db, x_platform_admin_id, request, x_csrf_token, unsafe=True)
    if not payload.get("reason"):
        _blocked("support_access_reason_required", "Support access requires an audited reason")
    organization_id = payload.get("organization_id")
    if not organization_id:
        _blocked("organization_id_required", "organization_id is required")
    row = models.SupportAccessEvent(
        platform_admin_id=to_uuid(admin["id"]),
        organization_id=to_uuid(organization_id),
        branch_id=to_uuid(payload.get("branch_id")) if payload.get("branch_id") else None,
        reason=payload["reason"],
        action="START",
        started_at=datetime.now(timezone.utc),
        metadata_json=payload.get("metadata") or {},
    )
    db.add(row)
    db.flush()
    result = model_to_dict(row)
    audit = _platform_audit(db, organization_id, admin["id"], action="support_access.started", entity_type="support_access_event", entity_id=result["id"], after=result)
    return _response_with_commit(db, result, audit)


@app.post("/super-admin/support-access/end")
def super_admin_support_access_end(payload: dict[str, Any], request: Request, x_platform_admin_id: str | None = Header(default=None, alias="X-Platform-Admin-Id"), x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"), db: Session = Depends(get_db)) -> dict[str, Any]:
    admin = _platform_admin(db, x_platform_admin_id, request, x_csrf_token, unsafe=True)
    event_id = payload.get("support_access_event_id") or payload.get("id")
    if not event_id:
        _blocked("support_access_event_id_required", "support access event id is required")
    row = db.get(models.SupportAccessEvent, to_uuid(event_id))
    if row is None:
        _not_found("support_access_event")
    before = model_to_dict(row)
    row.action = "END"
    row.ended_at = datetime.now(timezone.utc)
    db.flush()
    result = model_to_dict(row)
    audit = _platform_audit(db, str(row.organization_id), admin["id"], action="support_access.ended", entity_type="support_access_event", entity_id=result["id"], before=before, after=result)
    return _response_with_commit(db, result, audit)


@app.get("/branch-admin/subscription")
def branch_admin_subscription(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    return {"data": SubscriptionService(db).seat_summary(ctx.organization_id, ctx.branch_id)}


@app.post("/branch-admin/users/invite")
def branch_admin_invite_user(payload: dict[str, Any], ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    admin = _require_branch_admin(ctx, db)
    email = str(payload.get("email") or "").strip().lower()
    if not email:
        _blocked("email_required", "Invite email is required")
    role_name = str(payload.get("role_name") or "AGENT").strip().upper()
    branch_id = payload.get("branch_id") if admin.get("role_name") == "HQ_ADMIN" and payload.get("branch_id") else ctx.branch_id
    if role_name == "AGENT":
        if not branch_id:
            _blocked("branch_context_required", "Agent invite requires branch context")
        summary = SubscriptionService(db).seat_summary(ctx.organization_id, branch_id)
        if int(summary.get("available_agent_seats") or 0) <= 0:
            _blocked("agent_seat_limit_exceeded", "No available agent seat for invite")
    try:
        result = AuthService(db).create_invite(
            organization_id=ctx.organization_id,
            branch_id=branch_id,
            email=email,
            role_name=role_name,
            invited_by=ctx.actor_id,
        )
        email_result = AuthEmailService(db).create_invite_event(invite=result["invite"])
    except Exception as exc:
        _service_error(exc)
    data = {
        "invite": result["invite"],
        "manual_token_mode": email_result.manual_token_available,
        "display_once_only": True,
        "email_delivery_configured": email_result.delivery_configured,
        "email_delivery_status": email_result.event.get("status"),
        "auth_email_event": email_result.event,
    }
    if email_result.manual_token_available:
        data["dev_invite_token"] = result["token"]
    db.commit()
    return {"data": data}


@app.get("/branch-admin/invites")
def branch_admin_invites(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    return {"data": AuthService(db).list_invites(organization_id=ctx.organization_id, branch_id=ctx.branch_id)}


@app.get("/branch-admin/auth-email-events")
def branch_admin_auth_email_events(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    return {"data": AuthEmailService(db).list_events(organization_id=ctx.organization_id)}


@app.post("/branch-admin/invites/{invite_id}/revoke")
def branch_admin_revoke_invite(invite_id: str, ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    try:
        result = AuthService(db).revoke_invite(organization_id=ctx.organization_id, invite_id=invite_id, branch_id=ctx.branch_id, actor_id=ctx.actor_id)
    except Exception as exc:
        _service_error(exc)
    db.commit()
    return {"data": result}


@app.post("/auth/accept-invite")
def auth_accept_invite(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        result = AuthService(db).accept_invite(token=payload.get("token") or "", password=payload.get("password") or "", full_name=payload.get("full_name"))
        invite = result["invite"]
        seat = None
        if invite.get("role_name") == "AGENT":
            if not invite.get("branch_id"):
                raise ValueError("branch_context_required")
            seat = SubscriptionService(db).assign_agent_seat(
                invite["organization_id"],
                invite["branch_id"],
                result["user"]["id"],
                actor_id=invite.get("invited_by") or result["user"]["id"],
            )
        db.commit()
        return {"data": result | {"seat_assignment": seat, "accepted": True}}
    except PermissionError as exc:
        db.commit()
        _blocked(str(exc), str(exc).replace("_", " "), 403)
    except Exception as exc:
        db.rollback()
        _service_error(exc)


@app.post("/branch-admin/users/{user_id}/assign-seat")
def branch_admin_assign_seat(user_id: str, payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    if not ctx.branch_id:
        _blocked("branch_context_required", "Seat assignment requires X-Branch-Id")
    try:
        result = SubscriptionService(db).assign_agent_seat(ctx.organization_id, ctx.branch_id, user_id, actor_id=ctx.actor_id or "", subscription_id=(payload or {}).get("subscription_id"))
    except Exception as exc:
        _service_error(exc)
    return _response_with_commit(db, result)


@app.post("/branch-admin/users/{user_id}/release-seat")
def branch_admin_release_seat(user_id: str, payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    if not ctx.branch_id:
        _blocked("branch_context_required", "Seat release requires X-Branch-Id")
    result = SubscriptionService(db).release_agent_seat(ctx.organization_id, ctx.branch_id, user_id, actor_id=ctx.actor_id or "", status=(payload or {}).get("status") or "RELEASED")
    if result is None:
        _not_found("agent_seat_assignment")
    return _response_with_commit(db, result)


@app.get("/branch-admin/waba/configs")
def branch_admin_waba_configs(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    return {"data": WabaBranchConfigService(db).list_configs(ctx.organization_id, ctx.branch_id)}


@app.post("/branch-admin/waba/configs")
def branch_admin_create_waba_config(payload: dict[str, Any], ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    if not ctx.branch_id:
        _blocked("branch_context_required", "WABA branch config requires X-Branch-Id")
    result = WabaBranchConfigService(db).create_config(ctx.organization_id, ctx.branch_id, payload, actor_id=ctx.actor_id or "")
    return _response_with_commit(db, result)


@app.patch("/branch-admin/waba/configs/{config_id}")
def branch_admin_update_waba_config(config_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    result = WabaBranchConfigService(db).update_config(ctx.organization_id, config_id, payload, actor_id=ctx.actor_id or "")
    if result is None or (ctx.branch_id and result.get("branch_id") != ctx.branch_id):
        _not_found("waba_branch_config")
    return _response_with_commit(db, result)


@app.get("/branch-admin/routing")
def branch_admin_routing(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    service = LeadRoutingService(db)
    return {"data": {"active_rule": service.active_rule(ctx.organization_id, ctx.branch_id), "eligible_agents": service.eligible_agents(ctx.organization_id, ctx.branch_id, rule=service.active_rule(ctx.organization_id, ctx.branch_id)) if ctx.branch_id else []}}


@app.post("/branch-admin/routing/rules")
def branch_admin_create_routing_rule(payload: dict[str, Any], ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    if not ctx.branch_id:
        _blocked("branch_context_required", "Routing rule requires X-Branch-Id")
    result = LeadRoutingService(db).create_rule(ctx.organization_id, ctx.branch_id, payload, actor_id=ctx.actor_id or "")
    return _response_with_commit(db, result)


@app.post("/branch-admin/routing/assign-next")
def branch_admin_assign_next(payload: dict[str, Any], ctx: RequestContext = Depends(auth_write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    if not ctx.branch_id:
        _blocked("branch_context_required", "Routing assignment requires X-Branch-Id")
    result = LeadRoutingService(db).assign_next(ctx.organization_id, ctx.branch_id, actor_id=ctx.actor_id, lead_id=payload.get("lead_id"), conversation_id=payload.get("conversation_id"), reason=payload.get("reason") or "manual_branch_admin_assignment")
    return _response_with_commit(db, result)


@app.get("/branch-admin/sessions")
def branch_admin_sessions(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    _require_branch_admin(ctx, db)
    return {"data": SessionService(db).active_sessions_for_branch(ctx.organization_id, ctx.branch_id)}


@app.get("/branch-admin/performance")
def branch_admin_performance(ctx: RequestContext = Depends(auth_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": PerformanceMetricsService(db).branch_performance(ctx.organization_id, ctx.branch_id)}


@app.get("/contacts")
def contacts(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": _list_safe_many(ContactsRepository(db).list(ctx.organization_id))}


@app.post("/contacts")
def create_contact(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _create(db, ctx, ContactsRepository(db), "contact", payload, "contact.created")


@app.get("/contacts/{contact_id}")
def contact(contact_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = ContactsRepository(db).get(ctx.organization_id, contact_id)
    if row is None:
        _not_found("contact")
    return {"data": row}


@app.patch("/contacts/{contact_id}")
def update_contact(contact_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, ContactsRepository(db), "contact", contact_id, payload, "contact.updated")


@app.get("/leads")
def leads(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": _list_safe_many(LeadsRepository(db).list(ctx.organization_id))}


@app.post("/leads")
def create_lead(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _create(db, ctx, LeadsRepository(db), "lead", payload, "lead.created")


@app.get("/leads/{lead_id}")
def lead(lead_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = LeadsRepository(db).get(ctx.organization_id, lead_id)
    if row is None:
        _not_found("lead")
    return {"data": row}


@app.patch("/leads/{lead_id}")
def update_lead(lead_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, LeadsRepository(db), "lead", lead_id, payload, "lead.updated")


@app.post("/leads/{lead_id}/assign")
def assign_lead(lead_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, LeadsRepository(db), "lead", lead_id, {"owner_id": payload.get("owner_id")}, "lead.assigned")


@app.post("/leads/{lead_id}/note")
def note_lead(lead_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, LeadsRepository(db), "lead", lead_id, {"notes": payload.get("note") or payload.get("notes")}, "lead.note_added")


@app.post("/leads/{lead_id}/status")
def status_lead(lead_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, LeadsRepository(db), "lead", lead_id, {"status": payload.get("status")}, "lead.status_changed")


@app.get("/listings")
def listings(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": _list_safe_many(ListingsRepository(db).list(ctx.organization_id))}


@app.post("/listings")
def create_listing(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _create(db, ctx, ListingsRepository(db), "listing", payload, "listing.created")


@app.get("/listings/{listing_id}")
def listing(listing_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = ListingsRepository(db).get(ctx.organization_id, listing_id)
    if row is None:
        _not_found("listing")
    return {"data": row}


@app.patch("/listings/{listing_id}")
def update_listing(listing_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, ListingsRepository(db), "listing", listing_id, payload, "listing.updated")


def _search_query_text(q: str = "", area: str = "", budget: str = "") -> str:
    return " ".join(part for part in (q, area, budget) if str(part or "").strip()).strip()


@app.get("/search/listings")
def search_listings_api(q: str = "", area: str = "", budget: str = "", include_sold: bool = False, limit: int = 20, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from property_core.search_engine import search_listings

    return {
        "data": search_listings(
            ListingsRepository(db).list(ctx.organization_id, limit=1000),
            _search_query_text(q, area, budget),
            sold_comps=SoldCompsRepository(db).list(ctx.organization_id, limit=1000),
            include_sold=include_sold,
            limit=min(max(limit, 1), 50),
        )
    }


@app.get("/search/listings/full")
def search_listings_full_api(q: str = "", area: str = "", budget: str = "", include_sold: bool = False, limit: int = 20, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from property_core.search_engine import search_listings

    return {
        "data": search_listings(
            ListingsRepository(db).list(ctx.organization_id, limit=1000),
            _search_query_text(q, area, budget),
            sold_comps=SoldCompsRepository(db).list(ctx.organization_id, limit=1000),
            full_context=True,
            include_sold=include_sold,
            limit=min(max(limit, 1), 50),
        )
    }


@app.get("/search/buyer-requests")
def search_buyer_requests_api(q: str = "", area: str = "", budget: str = "", request_type: str | None = None, include_unknown: bool = False, limit: int = 20, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from property_core.search_engine import search_buyer_requests

    return {"data": search_buyer_requests(BuyerRequestsRepository(db).list(ctx.organization_id, limit=1000), _search_query_text(q, area, budget), request_type=request_type, include_unknown=include_unknown, limit=min(max(limit, 1), 50))}


@app.get("/search/requests")
def search_requests_api(q: str = "", area: str = "", budget: str = "", request_type: str | None = None, include_unknown: bool = False, limit: int = 20, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from property_core.search_engine import search_buyer_requests

    return {"data": search_buyer_requests(BuyerRequestsRepository(db).list(ctx.organization_id, limit=1000), _search_query_text(q, area, budget), request_type=request_type, include_unknown=include_unknown, limit=min(max(limit, 1), 50))}


@app.get("/search/sold-comps")
def search_sold_comps_api(q: str = "", area: str = "", budget: str = "", limit: int = 20, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from property_core.search_engine import search_sold_comps

    return {"data": search_sold_comps(SoldCompsRepository(db).list(ctx.organization_id, limit=1000), _search_query_text(q, area, budget), limit=min(max(limit, 1), 50))}


@app.get("/buyer-requests")
def buyer_requests(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": _list_safe_many(BuyerRequestsRepository(db).list(ctx.organization_id))}


@app.post("/buyer-requests")
def create_buyer_request(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _create(db, ctx, BuyerRequestsRepository(db), "buyer_request", payload, "buyer_request.created")


@app.get("/buyer-requests/{request_id}")
def buyer_request(request_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = BuyerRequestsRepository(db).get(ctx.organization_id, request_id)
    if row is None:
        _not_found("buyer_request")
    return {"data": row}


@app.patch("/buyer-requests/{request_id}")
def update_buyer_request(request_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, BuyerRequestsRepository(db), "buyer_request", request_id, payload, "buyer_request.updated")


@app.get("/tasks")
def tasks(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": TasksRepository(db).list(ctx.organization_id)}


@app.post("/tasks")
def create_task(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _create(db, ctx, TasksRepository(db), "task", payload, "task.created")


@app.patch("/tasks/{task_id}")
def update_task(task_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, TasksRepository(db), "task", task_id, payload, "task.updated")


@app.post("/tasks/{task_id}/complete")
def complete_task(task_id: str, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _update(db, ctx, TasksRepository(db), "task", task_id, {"status": "COMPLETED"}, "task.completed")


@app.get("/audit-logs")
def audit_logs(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": AuditLogsRepository(db).list(ctx.organization_id, limit=500)}


@app.post("/matches/run")
def run_matches(payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from property_core.match_engine import match_buyer_request_to_listings

    payload = payload or {}
    request_repo = BuyerRequestsRepository(db)
    listing_repo = ListingsRepository(db)
    match_repo = MatchesRepository(db)
    requests = [request_repo.get(ctx.organization_id, payload["buyer_request_id"])] if payload.get("buyer_request_id") else request_repo.list(ctx.organization_id)
    listings_rows = listing_repo.list(ctx.organization_id)
    generated: list[dict[str, Any]] = []
    for request in [item for item in requests if item]:
        for result in match_buyer_request_to_listings(request, listings_rows, min_score=int(payload.get("min_score", 50))):
            row = match_repo.create(
                ctx.organization_id,
                {
                    "buyer_request_id": result.buyer_request_id,
                    "listing_id": result.listing_id,
                    "score": result.score,
                    "confidence": getattr(result, "confidence", "medium"),
                    "score_breakdown": {"explanations": result.explanations, "blocked_reasons": result.blocked_reasons},
                    "status": "CANDIDATE",
                    "branch_id": request.get("branch_id"),
                },
                actor_id=ctx.actor_id,
                branch_id=request.get("branch_id") or ctx.branch_id,
            )
            for reason in result.explanations:
                match_repo.create_explanation(ctx.organization_id, {"match_id": row["id"], "reason_code": reason, "details": result.as_dict(), "branch_id": row.get("branch_id")}, actor_id=ctx.actor_id, branch_id=row.get("branch_id"))
            generated.append(row | {"explanations": result.explanations, "blocked_reasons": result.blocked_reasons})
    audit = _audit(db, ctx, action="matches.run", entity_type="match", after={"count": len(generated)})
    return _response_with_commit(db, generated, audit)


@app.get("/matches")
def matches(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = MatchesRepository(db).list(ctx.organization_id)
    return {"data": [row | {"explanations": MatchesRepository(db).list_explanations(ctx.organization_id, row["id"])} for row in rows]}


@app.get("/matches/{match_id}")
def match_detail(match_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    repo = MatchesRepository(db)
    row = repo.get(ctx.organization_id, match_id)
    if row is None:
        _not_found("match")
    return {"data": row | {"explanations": repo.list_explanations(ctx.organization_id, match_id)}}


@app.get("/sold-comps")
def sold_comps(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": _list_safe_many(SoldCompsRepository(db).list(ctx.organization_id))}


@app.post("/sold-comps")
def create_sold_comp(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _create(db, ctx, SoldCompsRepository(db), "sold_comp", payload, "sold_comp.created")


@app.post("/value-checks/run")
def run_value_check(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from property_core.sold_comp_value import value_check

    listing_id = payload.get("listing_id")
    listings_repo = ListingsRepository(db)
    listing_rows = [listings_repo.get(ctx.organization_id, listing_id)] if listing_id else [listing for listing in listings_repo.list(ctx.organization_id) if listing.get("status") == "ACTIVE"]
    listing_rows = [listing for listing in listing_rows if listing]
    if not listing_rows:
        _not_found("listing")
    comps = SoldCompsRepository(db).list(ctx.organization_id)
    rows = []
    for listing_row in listing_rows:
        result = value_check(listing_row, comps)
        row = ValueChecksRepository(db).create(ctx.organization_id, {"listing_id": listing_row["id"], "verdict": result.verdict, "confidence": result.confidence, "payload": result.as_dict(), "branch_id": listing_row.get("branch_id")}, actor_id=ctx.actor_id, branch_id=listing_row.get("branch_id") or ctx.branch_id)
        rows.append(row | {"listing": listing_row, "result": result.as_dict(), "section": _deal_section(result.verdict)})
    audit = _audit(db, ctx, action="value_check.run", entity_type="value_check", after={"count": len(rows), "listing_id": listing_id})
    return _response_with_commit(db, rows[0] if listing_id else rows, audit)


@app.get("/value-checks")
def value_checks(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": ValueChecksRepository(db).list(ctx.organization_id)}


def _deal_section(verdict: str) -> str:
    if verdict == "UNDER_MARKET_STRONG":
        return "BEST_ACTIVE_DEALS"
    if verdict in {"UNDER_MARKET_WEAK", "FAIR"}:
        return "FAIR_NEGOTIATION"
    if verdict == "OVERPRICED":
        return "OVERPRICED"
    return "INSUFFICIENT_EVIDENCE"


@app.get("/deal-radar")
def deal_radar(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from property_core.sold_comp_value import value_check

    listings = [listing for listing in ListingsRepository(db).list(ctx.organization_id) if listing.get("status") == "ACTIVE"]
    comps = SoldCompsRepository(db).list(ctx.organization_id)
    sections: dict[str, list[dict[str, Any]]] = {"BEST_ACTIVE_DEALS": [], "FAIR_NEGOTIATION": [], "OVERPRICED": [], "INSUFFICIENT_EVIDENCE": []}
    for listing in listings:
        result = value_check(listing, comps)
        sections[_deal_section(result.verdict)].append({"listing": listing, "result": result.as_dict()})
    return {
        "data": {
            "sections": sections,
            "summary": {section: len(rows) for section, rows in sections.items()},
            "disclaimer": "Decision support only; not a guaranteed valuation or legal appraisal.",
        }
    }


@app.get("/conversations")
def conversations(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = ConversationsRepository(db).list(ctx.organization_id)
    repo = ConversationsRepository(db)
    enriched = []
    for row in rows:
        messages = repo.list_messages(ctx.organization_id, row["id"])
        last_inbound = next((message for message in reversed(messages) if message.get("direction") == "INBOUND"), None)
        enriched.append(row | {"triage_status": row.get("status") or "NEEDS_REPLY", "last_inbound_preview": (last_inbound or {}).get("body")})
    return {"data": enriched}


@app.get("/conversations/{conversation_id}")
def conversation(conversation_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    repo = ConversationsRepository(db)
    row = repo.get(ctx.organization_id, conversation_id)
    if row is None:
        _not_found("conversation")
    messages = repo.list_messages(ctx.organization_id, conversation_id)
    drafts = MessageDraftsRepository(db).list(ctx.organization_id)
    conversation_drafts = [draft for draft in drafts if draft.get("conversation_id") == conversation_id]
    triage_status = "WAITING_APPROVAL" if any(draft.get("status") == "WAITING_APPROVAL" for draft in conversation_drafts) else row.get("status") or "NEEDS_REPLY"
    from property_core.waba_lead_summary import build_waba_lead_summary

    return {"data": row | {"messages": messages, "drafts": conversation_drafts, "triage_status": triage_status, "lead_summary": build_waba_lead_summary(messages)}}


@app.get("/conversations/{conversation_id}/lead-summary")
def conversation_lead_summary(conversation_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    repo = ConversationsRepository(db)
    row = repo.get(ctx.organization_id, conversation_id)
    if row is None:
        _not_found("conversation")
    from property_core.waba_lead_summary import build_waba_lead_summary

    return {"data": build_waba_lead_summary(repo.list_messages(ctx.organization_id, conversation_id))}


@app.post("/waba/webhook/dev-ingest")
def waba_dev_ingest(
    payload: dict[str, Any],
    x_organization_id: str | None = Header(default=None, alias="X-Organization-Id"),
    x_actor_id: str | None = Header(default=None, alias="X-Actor-Id"),
    x_branch_id: str | None = Header(default=None, alias="X-Branch-Id"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not x_actor_id:
        _blocked("actor_context_required", "Missing X-Actor-Id")
    phone_number_id = payload.get("phone_number_id")
    if phone_number_id:
        mapped = WabaBranchConfigService(db).resolve_phone_number(str(phone_number_id))
        if mapped is None:
            _blocked("waba_phone_number_unconfigured", "phone_number_id is not mapped to a tenant branch")
        if mapped.get("blocked_reason"):
            _blocked(mapped["blocked_reason"], "WABA inbound is not enabled for this branch")
        ctx = RequestContext(organization_id=mapped["organization_id"], actor_id=x_actor_id, branch_id=mapped["branch_id"])
    else:
        try:
            ctx = build_context(organization_id=x_organization_id, actor_id=x_actor_id, branch_id=x_branch_id, require_actor=True)
        except TenantContextError as exc:
            raise HTTPException(status_code=400, detail=error_payload(str(exc), "Missing X-Organization-Id")) from exc
        except ActorContextError as exc:
            raise HTTPException(status_code=400, detail=error_payload(str(exc), "Missing X-Actor-Id")) from exc
    conversation_repo = ConversationsRepository(db)
    message_repo = MessagesRepository(db)
    waba_repo = WabaEventsRepository(db)
    conversation_id = payload.get("conversation_id")
    if conversation_id:
        conversation = conversation_repo.get(ctx.organization_id, conversation_id)
        if conversation is None:
            _not_found("conversation")
    else:
        conversation = conversation_repo.create(ctx.organization_id, {"contact_id": payload.get("contact_id"), "channel": "WABA", "status": "NEEDS_REPLY", "branch_id": ctx.branch_id}, actor_id=ctx.actor_id, branch_id=ctx.branch_id)
    message = message_repo.create(ctx.organization_id, {"conversation_id": conversation["id"], "direction": "INBOUND", "body": payload.get("body") or payload.get("text") or "", "external_message_id": payload.get("external_message_id"), "status": "RECEIVED", "branch_id": conversation.get("branch_id")}, actor_id=ctx.actor_id, branch_id=conversation.get("branch_id") or ctx.branch_id)
    conversation_repo.update(ctx.organization_id, conversation["id"], {"status": "NEEDS_REPLY", "latest_message_at": message.get("created_at")}, actor_id=ctx.actor_id)
    event = waba_repo.create(ctx.organization_id, {"event_type": "DEV_INGEST", "payload": payload, "status": "RECEIVED", "branch_id": conversation.get("branch_id")}, actor_id=ctx.actor_id, branch_id=conversation.get("branch_id") or ctx.branch_id)
    routing = None
    if conversation.get("branch_id"):
        routing = LeadRoutingService(db).assign_next(ctx.organization_id, conversation["branch_id"], actor_id=ctx.actor_id, conversation_id=conversation["id"], reason="waba_dev_ingest_round_robin")
    audit = _audit(db, ctx, action="waba.inbound_ingested", entity_type="message", entity_id=message["id"], after={"message": message, "waba_event": event, "routing": routing, "outbound_sent": False})
    return _response_with_commit(db, {"conversation": conversation, "message": message, "waba_event": event, "routing": routing, "outbound_sent": False}, audit)


@app.post("/conversations/{conversation_id}/draft-reply")
def draft_reply(conversation_id: str, payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    conversation = ConversationsRepository(db).get(ctx.organization_id, conversation_id)
    if conversation is None:
        _not_found("conversation")
    from property_core.waba_lead_summary import build_waba_lead_summary

    lead_summary = build_waba_lead_summary(ConversationsRepository(db).list_messages(ctx.organization_id, conversation_id))
    body = payload.get("body") or lead_summary.get("suggested_reply") or "Terima kasih, saya cekkan opsi yang paling cocok dulu ya."
    draft = MessageDraftsRepository(db).create(ctx.organization_id, {"conversation_id": conversation_id, "body": body, "status": "DRAFT", "branch_id": conversation.get("branch_id")}, actor_id=ctx.actor_id, branch_id=conversation.get("branch_id") or ctx.branch_id)
    ConversationsRepository(db).update(ctx.organization_id, conversation_id, {"status": "NEEDS_REPLY"}, actor_id=ctx.actor_id)
    audit = _audit(db, ctx, action="message_draft.created", entity_type="message_draft", entity_id=draft["id"], after=draft | {"lead_summary": lead_summary, "outbound_sent": False})
    return _response_with_commit(db, draft | {"lead_summary": lead_summary, "outbound_sent": False}, audit)


@app.post("/message-drafts/{draft_id}/submit-for-approval")
def submit_draft(draft_id: str, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    drafts = MessageDraftsRepository(db)
    before, draft = drafts.update(ctx.organization_id, draft_id, {"status": "WAITING_APPROVAL"}, actor_id=ctx.actor_id)
    if draft is None:
        _not_found("message_draft")
    approval = __import__("app.repositories.approvals_repository", fromlist=["ApprovalsRepository"]).ApprovalsRepository(db).create(ctx.organization_id, {"entity_type": "message_draft", "entity_id": draft_id, "status": "WAITING_APPROVAL", "requested_by": ctx.actor_id, "branch_id": draft.get("branch_id")}, actor_id=ctx.actor_id, branch_id=draft.get("branch_id") or ctx.branch_id)
    drafts.update(ctx.organization_id, draft_id, {"approval_id": approval["id"]}, actor_id=ctx.actor_id)
    ConversationsRepository(db).update(ctx.organization_id, draft["conversation_id"], {"status": "WAITING_APPROVAL"}, actor_id=ctx.actor_id)
    audit = _audit(db, ctx, action="approval.submitted", entity_type="approval", entity_id=approval["id"], before=before, after={"approval": approval, "draft": draft, "outbound_sent": False})
    return _response_with_commit(db, {"approval": approval, "draft": draft | {"approval_id": approval["id"]}, "outbound_sent": False}, audit)


@app.get("/approvals")
def approvals(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from app.repositories.approvals_repository import ApprovalsRepository

    return {"data": ApprovalsRepository(db).list(ctx.organization_id)}


@app.get("/approvals/{approval_id}")
def approval_detail(approval_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    from app.repositories.approvals_repository import ApprovalsRepository

    row = ApprovalsRepository(db).get(ctx.organization_id, approval_id)
    if row is None:
        _not_found("approval")
    return {"data": row}


def _set_approval_status(approval_id: str, status: str, ctx: RequestContext, db: Session, reason: str | None = None) -> dict[str, Any]:
    from app.repositories.approvals_repository import ApprovalsRepository

    approvals_repo = ApprovalsRepository(db)
    before, approval = approvals_repo.update(ctx.organization_id, approval_id, {"status": status, "decided_by": ctx.actor_id, "decision_reason": reason}, actor_id=ctx.actor_id)
    if approval is None:
        _not_found("approval")
    draft_update = None
    if approval["entity_type"] == "message_draft":
        _, draft_update = MessageDraftsRepository(db).update(ctx.organization_id, approval["entity_id"], {"status": status}, actor_id=ctx.actor_id)
        if draft_update:
            conversation_status = "REPLIED" if status == "APPROVED" else "NEEDS_REPLY"
            ConversationsRepository(db).update(ctx.organization_id, draft_update["conversation_id"], {"status": conversation_status}, actor_id=ctx.actor_id)
    audit = _audit(db, ctx, action=f"approval.{status.lower()}", entity_type="approval", entity_id=approval_id, before=before, after={"approval": approval, "draft": draft_update, "outbound_sent": False, "send_blocked_reason": "send_endpoint_not_implemented_in_mvp"})
    return _response_with_commit(db, approval | {"outbound_sent": False, "send_blocked_reason": "send_endpoint_not_implemented_in_mvp"}, audit)


@app.post("/approvals/{approval_id}/approve")
def approve(approval_id: str, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _set_approval_status(approval_id, "APPROVED", ctx, db)


@app.post("/approvals/{approval_id}/reject")
def reject(approval_id: str, payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _set_approval_status(approval_id, "REJECTED", ctx, db, reason=(payload or {}).get("reason"))


@app.get("/dashboard/agent")
def dashboard_agent(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).manager_payload(ctx.organization_id, ctx.branch_id)}


@app.get("/agent/actions/today")
def agent_actions_today(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": AgentActionService(db).today_actions(ctx.organization_id, ctx.branch_id)}


def _agent_action_outcome(action_id: str, outcome: str, payload: dict[str, Any] | None, ctx: RequestContext, db: Session) -> dict[str, Any]:
    state = AgentActionService(db).record_action_status(
        ctx.organization_id,
        action_id,
        outcome,
        actor_id=ctx.actor_id or "",
        branch_id=ctx.branch_id,
        reason=(payload or {}).get("reason") or "",
    )
    if state is None:
        _not_found("agent_action")
    audit = _audit(db, ctx, action="agent_action.status_changed", entity_type="agent_action", after={"action_state": state, "outbound_sent": False})
    return _response_with_commit(db, {"action_state": state, "outbound_sent": False}, audit)


@app.post("/agent/actions/{action_id}/done")
def agent_action_done(action_id: str, payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _agent_action_outcome(action_id, "done", payload, ctx, db)


@app.post("/agent/actions/{action_id}/snooze")
def agent_action_snooze(action_id: str, payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    days = int((payload or {}).get("days") or 7)
    return _agent_action_outcome(action_id, "snooze_30" if days >= 30 else "snooze_7", payload, ctx, db)


@app.post("/agent/actions/{action_id}/nurture")
def agent_action_nurture(action_id: str, payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _agent_action_outcome(action_id, "nurture_90", payload, ctx, db)


@app.post("/agent/actions/{action_id}/suppress")
def agent_action_suppress(action_id: str, payload: dict[str, Any] | None = None, ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _agent_action_outcome(action_id, "suppressed", payload, ctx, db)


@app.get("/dashboard/manager")
def dashboard_manager(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).manager_payload(ctx.organization_id, ctx.branch_id)}


@app.get("/dashboard/hq")
def dashboard_hq(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).hq_payload(ctx.organization_id)}


@app.get("/analytics/branch")
def analytics_branch(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).branch_analytics(ctx.organization_id, ctx.branch_id)}


@app.get("/analytics/hq")
def analytics_hq(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).hq_analytics(ctx.organization_id)}


@app.get("/analytics/agents")
def analytics_agents(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).agent_analytics(ctx.organization_id, ctx.branch_id)}


@app.get("/analytics/areas")
def analytics_areas(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).area_analytics(ctx.organization_id)}


@app.get("/analytics/pipeline")
def analytics_pipeline(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).pipeline_analytics(ctx.organization_id)}


@app.get("/analytics/import-quality")
def analytics_import_quality(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": DashboardRepository(db).import_quality_analytics(ctx.organization_id)}


@app.get("/analytics/agent-performance")
def analytics_agent_performance(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": PerformanceMetricsService(db).agent_performance(ctx.organization_id, ctx.branch_id)}


@app.get("/analytics/routing")
def analytics_routing(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": PerformanceMetricsService(db).routing_metrics(ctx.organization_id, ctx.branch_id)}


@app.get("/imports")
def imports(ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"data": ImportJobsRepository(db).list(ctx.organization_id)}


def _preview_import(import_type: str, payload: dict[str, Any], ctx: RequestContext, db: Session) -> dict[str, Any]:
    rows = _normalize_import_payload(payload, import_type)
    if not rows:
        raise HTTPException(status_code=400, detail=error_payload("import_rows_required", "Provide rows, items, or text for import preview"))
    batch_hash = _source_hash({"import_type": import_type, "rows": rows})
    import_batch_id = payload.get("import_batch_id") or f"{import_type}:{batch_hash[:16]}"
    existing_phones = {contact.get("normalized_phone") for contact in ContactsRepository(db).list(ctx.organization_id) if contact.get("normalized_phone")}
    seen_phones: set[str] = set()
    previews = [_preview_row(import_type, row, existing_phones=existing_phones, seen_phones=seen_phones, import_batch_id=import_batch_id) for row in rows]
    summary = {status: sum(1 for preview in previews if preview["status"] == status) for status in ["VALID", "WARNING", "DUPLICATE", "REJECTED"]}
    job = ImportJobsRepository(db).create(
        ctx.organization_id,
        {
            "source_type": payload.get("source_type") or "SUPERVISED_PASTE",
            "import_type": import_type,
            "status": "PREVIEWED",
            "summary": summary,
            "source_hash": batch_hash,
            "import_batch_id": import_batch_id,
            "branch_id": ctx.branch_id,
        },
        actor_id=ctx.actor_id,
        branch_id=ctx.branch_id,
    )
    file = ImportFilesRepository(db).create(
        ctx.organization_id,
        {
            "import_job_id": job["id"],
            "filename": payload.get("filename") or f"{import_type}-preview.json",
            "content_sha256": batch_hash,
            "source_hash": batch_hash,
            "status": "PREVIEWED",
            "branch_id": ctx.branch_id,
        },
        actor_id=ctx.actor_id,
        branch_id=ctx.branch_id,
    )
    persisted_rows = []
    for index, preview in enumerate(previews, start=1):
        normalized = preview.get("normalized") or {}
        persisted_rows.append(
            ImportRowsRepository(db).create(
                ctx.organization_id,
                {
                    "import_file_id": file["id"],
                    "row_number": index,
                    "raw_payload": preview,
                    "status": preview["status"],
                    "source_hash": normalized.get("source_hash"),
                    "raw_text": normalized.get("raw_post_text") or normalized.get("raw_inbound_text"),
                    "source_message_key": normalized.get("source_message_key"),
                    "row_classification": preview["status"],
                    "parse_confidence": normalized.get("source_confidence") or normalized.get("confidence"),
                    "warnings": preview.get("warnings") or [],
                    "rejected_reason": ",".join(preview.get("warnings") or []) if preview["status"] == "REJECTED" else None,
                    "branch_id": ctx.branch_id,
                },
                actor_id=ctx.actor_id,
                branch_id=ctx.branch_id,
            )
        )
    audit = _audit(db, ctx, action=f"import.{import_type}.preview", entity_type="import_job", entity_id=job["id"], after={"summary": summary, "mutation": "preview_rows_only"})
    return _response_with_commit(db, {"import_job": job, "import_file": file, "rows": persisted_rows, "summary": summary}, audit)


def _commit_import(import_type: str, payload: dict[str, Any], ctx: RequestContext, db: Session) -> dict[str, Any]:
    import_job_id = payload.get("import_job_id")
    if not import_job_id:
        raise HTTPException(status_code=400, detail=error_payload("import_evidence_required", "Commit requires a preview import_job_id"))
    job_repo = ImportJobsRepository(db)
    job = job_repo.get(ctx.organization_id, import_job_id)
    if job is None or job.get("import_type") != import_type:
        _not_found("import_job")
    rows_repo = ImportRowsRepository(db)
    rows = rows_repo.list_for_job(ctx.organization_id, import_job_id)
    if not rows:
        raise HTTPException(status_code=400, detail=error_payload("import_rows_missing", "Preview rows are missing; commit is blocked"))
    results: list[dict[str, Any]] = []
    committed = 0
    skipped = 0
    existing_phones = {contact.get("normalized_phone") for contact in ContactsRepository(db).list(ctx.organization_id) if contact.get("normalized_phone")}
    for row in rows:
        preview = row.get("raw_payload") or {}
        if row.get("status") != "VALID":
            skipped += 1
            results.append({"import_row_id": row["id"], "status": "SKIPPED", "reason": row.get("status")})
            continue
        normalized = preview.get("normalized") or {}
        if import_type == "leads":
            phone = _lead_phone(normalized)
            if phone and phone in existing_phones:
                rows_repo.update(ctx.organization_id, row["id"], {"status": "DUPLICATE_AT_COMMIT"}, actor_id=ctx.actor_id)
                skipped += 1
                results.append({"import_row_id": row["id"], "status": "SKIPPED", "reason": "duplicate_phone"})
                continue
        created = _commit_import_row(import_type, normalized, ctx, db)
        committed_entity_type = {"listings": "listing", "buyer-requests": "buyer_request", "sold-comps": "sold_comp", "leads": "lead"}.get(import_type, import_type)
        committed_entity_id = created.get("id") if isinstance(created, dict) else None
        if import_type == "leads" and isinstance(created, dict):
            committed_entity_type = "lead"
            committed_entity_id = (created.get("lead") or {}).get("id")
        rows_repo.update(
            ctx.organization_id,
            row["id"],
            {"status": "COMMITTED", "committed_entity_type": committed_entity_type, "committed_entity_id": committed_entity_id},
            actor_id=ctx.actor_id,
        )
        committed += 1
        if import_type == "leads":
            contact = created.get("contact") if isinstance(created, dict) else None
            if contact and contact.get("normalized_phone"):
                existing_phones.add(contact["normalized_phone"])
        results.append({"import_row_id": row["id"], "status": "COMMITTED", "created": created})
    summary = {"committed": committed, "skipped": skipped, "total": len(rows)}
    before, updated_job = job_repo.update(ctx.organization_id, import_job_id, {"status": "COMMITTED", "summary": (job.get("summary") or {}) | summary}, actor_id=ctx.actor_id)
    audit = _audit(db, ctx, action=f"import.{import_type}.commit", entity_type="import_job", entity_id=import_job_id, before=before, after={"job": updated_job, "summary": summary})
    return _response_with_commit(db, {"import_job": updated_job, "summary": summary, "results": results}, audit)


@app.post("/imports/listings/preview")
def preview_listings_import(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _preview_import("listings", payload, ctx, db)


@app.post("/imports/listings/commit")
def commit_listings_import(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _commit_import("listings", payload, ctx, db)


@app.post("/imports/buyer-requests/preview")
def preview_buyer_requests_import(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _preview_import("buyer-requests", payload, ctx, db)


@app.post("/imports/buyer-requests/commit")
def commit_buyer_requests_import(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _commit_import("buyer-requests", payload, ctx, db)


@app.post("/imports/leads/preview")
def preview_leads_import(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _preview_import("leads", payload, ctx, db)


@app.post("/imports/leads/commit")
def commit_leads_import(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _commit_import("leads", payload, ctx, db)


@app.post("/imports/sold-comps/preview")
def preview_sold_comps_import(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _preview_import("sold-comps", payload, ctx, db)


@app.post("/imports/sold-comps/commit")
def commit_sold_comps_import(payload: dict[str, Any], ctx: RequestContext = Depends(write_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _commit_import("sold-comps", payload, ctx, db)


@app.get("/imports/{import_job_id}")
def import_detail(import_job_id: str, ctx: RequestContext = Depends(tenant_context), db: Session = Depends(get_db)) -> dict[str, Any]:
    job = ImportJobsRepository(db).get(ctx.organization_id, import_job_id)
    if job is None:
        _not_found("import_job")
    files = ImportFilesRepository(db).list_for_job(ctx.organization_id, import_job_id)
    rows = ImportRowsRepository(db).list_for_job(ctx.organization_id, import_job_id)
    return {"data": job | {"files": files, "rows": rows}}
