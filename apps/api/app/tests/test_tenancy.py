from __future__ import annotations

import unittest

from app.core.tenancy import ActorContextError, TenantContextError, build_context, require_actor_context_value, require_tenant_context_value


class TenancyTest(unittest.TestCase):
    def test_missing_tenant_fails_closed(self) -> None:
        with self.assertRaises(TenantContextError):
            require_tenant_context_value(None)

    def test_missing_actor_fails_write_context(self) -> None:
        with self.assertRaises(ActorContextError):
            require_actor_context_value(None)

    def test_build_context(self) -> None:
        ctx = build_context(organization_id="org-1", actor_id="actor-1", require_actor=True)
        self.assertEqual(ctx.organization_id, "org-1")
        self.assertEqual(ctx.actor_id, "actor-1")


if __name__ == "__main__":
    unittest.main()

