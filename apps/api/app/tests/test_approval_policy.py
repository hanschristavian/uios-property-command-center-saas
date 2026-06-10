from __future__ import annotations

import unittest

from app.core.audit import build_audit_event
from app.core.tenancy import RequestContext
from property_core.safety import require_human_approval


class ApprovalPolicyTest(unittest.TestCase):
    def test_approval_does_not_bypass_missing_integration(self) -> None:
        result = require_human_approval(approval_status="APPROVED", integration_configured=False)
        self.assertFalse(result.allowed)
        self.assertEqual(result.blocked_reason, "integration_not_configured")

    def test_audit_event_marks_outbound_false(self) -> None:
        ctx = RequestContext(organization_id="org-1", actor_id="actor-1")
        audit = build_audit_event(context=ctx, action="approval.approved", entity_type="approval", entity_id="approval-1")
        self.assertFalse(audit["outbound_sent"])
        self.assertEqual(audit["organization_id"], "org-1")


if __name__ == "__main__":
    unittest.main()

