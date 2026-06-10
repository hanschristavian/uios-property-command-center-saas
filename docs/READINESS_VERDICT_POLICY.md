# Readiness Verdict Policy

Date: 2026-05-22

This policy defines the only readiness labels allowed for UIOS Property Command Center SaaS. Use the most conservative label that matches verified evidence.

## NOT_READY

Use `NOT_READY` when any critical readiness check fails:

- backend or property-core tests fail;
- frontend typecheck or build fails;
- required readiness docs are missing;
- pilot readiness script cannot run;
- a WABA/client outbound send route exists in the MVP;
- obvious real secrets are present in the repo;
- the SaaS has a runtime dependency on `/Users/hanschristavian/unified-income-os`;
- old UIOS runtime files were mutated;
- safety guardrails fail.

`NOT_READY` exits nonzero from `scripts/pilot_readiness_check.sh`.

## INTERNAL_DEMO_READY

Use `INTERNAL_DEMO_READY` when all internal demo checks pass:

- tests pass;
- frontend typecheck/build pass;
- demo, onboarding, success-metrics, pricing, and audit docs exist;
- no send endpoint exists;
- no real secrets are detected;
- no old UIOS mutation or runtime dependency exists;
- no Meta API call, live LLM call, scraping, or unofficial WhatsApp API is active;
- Docker/Postgres/migration/seed are unavailable or not fully verified.

This is the maximum verdict when Docker/Postgres are missing locally and no alternative DB path is explicitly verified. It means the product can be demonstrated internally with clear environment blockers, not deployed to a paying branch.

## FRIENDLY_PILOT_READY

Use `FRIENDLY_PILOT_READY` only when all internal demo checks pass and:

- Docker or an equivalent clean environment is available;
- `docker compose config` passes or the approved equivalent deployment config is verified;
- the DB connection is verified;
- Alembic migrations run against the pilot DB;
- demo seed runs against that DB;
- `scripts/pilot_readiness_check.sh` passes;
- onboarding, demo script, success metrics, and pricing docs are complete;
- WABA remains receive-only or live WABA send is explicitly out of scope;
- pilot operations are limited to supervised data and no autonomous outbound.

Friendly pilot readiness is allowed for an internal/friendly branch pilot, not paid production.

## PAID_BRANCH_PILOT_READY

Use `PAID_BRANCH_PILOT_READY` only when all friendly pilot checks pass and:

- Docker/Postgres or the approved production-equivalent deployment path is verified;
- backup and restore are tested;
- support owner and escalation path are documented;
- onboarding checklist is complete for the target client;
- deployment/staging path is documented;
- monitoring and logging basics are implemented and documented;
- no unauthorized outbound path exists;
- WABA live-send, if later implemented, is manual, approval-aware, audited, and credential-gated.

Do not use this verdict from tests alone. Passing tests without backup/restore/support/deployment verification is not enough.

## Hard Cap Rule

If Docker/Postgres are missing locally and no alternative DB/migration/seed path is explicitly verified, the maximum verdict is:

```text
INTERNAL_DEMO_READY
```

If any safety guard fails, the verdict is:

```text
NOT_READY
```
