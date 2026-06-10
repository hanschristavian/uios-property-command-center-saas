from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class OutboundPolicyResult:
    allowed: bool
    blocked_reason: str | None
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "allowed": self.allowed,
            "blocked_reason": self.blocked_reason,
            "warnings": list(self.warnings),
        }


def require_human_approval(*, approval_status: str | None, integration_configured: bool = False, do_not_contact: bool = False) -> OutboundPolicyResult:
    if do_not_contact:
        return OutboundPolicyResult(False, "do_not_contact")
    if approval_status != "APPROVED":
        return OutboundPolicyResult(False, "approval_required")
    if not integration_configured:
        return OutboundPolicyResult(False, "integration_not_configured")
    return OutboundPolicyResult(True, None, ["manual_operator_action_required"])


def integration_blocked_reason(*, credentials_present: bool, tenant_config_present: bool, live_enabled: bool) -> str | None:
    if not tenant_config_present:
        return "tenant_config_missing"
    if not credentials_present:
        return "credentials_missing"
    if not live_enabled:
        return "live_integration_disabled"
    return None

