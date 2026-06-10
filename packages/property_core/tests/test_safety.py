from __future__ import annotations

import unittest

from property_core.safety import integration_blocked_reason, require_human_approval


class SafetyTest(unittest.TestCase):
    def test_approval_required(self) -> None:
        result = require_human_approval(approval_status="DRAFT", integration_configured=True)
        self.assertFalse(result.allowed)
        self.assertEqual(result.blocked_reason, "approval_required")

    def test_missing_integration_blocks_even_after_approval(self) -> None:
        result = require_human_approval(approval_status="APPROVED", integration_configured=False)
        self.assertFalse(result.allowed)
        self.assertEqual(result.blocked_reason, "integration_not_configured")

    def test_blocked_reason(self) -> None:
        self.assertEqual(
            integration_blocked_reason(credentials_present=False, tenant_config_present=True, live_enabled=True),
            "credentials_missing",
        )


if __name__ == "__main__":
    unittest.main()

