from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PermissionDecision:
    allowed: bool
    blocked_reason: str | None = None


ROLE_PERMISSIONS: dict[str, set[str]] = {
    "SUPER_ADMIN": {"*"},
    "SUPPORT_ADMIN": {"platform:read", "support:access", "tenant:read"},
    "BILLING_ADMIN": {"platform:read", "subscription:read", "subscription:write", "billing:read"},
    "OWNER": {"*"},
    "HQ_ADMIN": {"*"},
    "BRANCH_OWNER": {
        "branch:admin",
        "subscription:read",
        "seat:write",
        "waba_config:write",
        "routing:write",
        "session:manage",
        "analytics:read",
        "dashboard:read",
    },
    "BRANCH_MANAGER": {
        "branch:admin",
        "subscription:read",
        "seat:write",
        "waba_config:write",
        "routing:write",
        "session:manage",
        "analytics:read",
        "lead:write",
        "listing:write",
        "approval:write",
        "dashboard:read",
    },
    "IMPLEMENTATION_CONSULTANT": {"tenant:read", "import:write", "dashboard:read", "analytics:read"},
    "AGENT": {"lead:write", "task:write", "draft:write", "dashboard:read", "session:self"},
    "VIEWER": {"dashboard:read"},
}


SUPER_ADMIN_ROLES = {"SUPER_ADMIN", "SUPPORT_ADMIN", "BILLING_ADMIN"}
BRANCH_ADMIN_ROLES = {"BRANCH_OWNER", "BRANCH_MANAGER", "HQ_ADMIN", "OWNER", "ADMIN"}


def check_permission(role: str, permission: str) -> PermissionDecision:
    permissions = ROLE_PERMISSIONS.get(role, set())
    if "*" in permissions or permission in permissions:
        return PermissionDecision(True)
    return PermissionDecision(False, "permission_denied")
