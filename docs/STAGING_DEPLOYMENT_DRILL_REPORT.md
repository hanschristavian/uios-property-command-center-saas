# Staging Deployment Drill Report

Date: 2026-05-31

## Status

Slice 14 is **PARTIAL**.

The SaaS repo now includes fail-closed staging drill tooling:

- `infra/deploy/staging.env.example`
- `scripts/staging_deployment_drill.py`
- `scripts/staging_deployment_drill.sh`
- `make staging-drill`
- `results/staging_deployment_drill/latest.json`
- `results/staging_deployment_drill/latest.md`

## Current Expected Verdict

`STAGING_DRILL_BLOCKED_EXTERNAL_TARGET`

This is expected until a real staging target is chosen and evidence is supplied.

Latest local run:

- generated report: `results/staging_deployment_drill/latest.json`;
- pass: 6;
- warn: 8;
- fail: 0;
- hard blockers: 0;
- readiness cap: `FRIENDLY_PILOT_READY`.

## What The Drill Verifies Locally

- required staging/deployment/support docs exist;
- staging env template has required keys;
- FastAPI route registry has no outbound-looking send path;
- obvious real secret scan passes;
- old UIOS runtime dependency scan passes;
- Alembic current-at-head can be checked when a staging DB URL is supplied;
- readiness cap remains `FRIENDLY_PILOT_READY`;
- no paid-pilot verdict is produced by local-only checks.

## External Evidence Still Required

- named staging target and environment owner;
- API/web/worker deployed against staging services;
- staging secrets stored outside the repo;
- Alembic migrations run against staging Postgres or managed equivalent;
- seed run only against an explicitly marked staging demo tenant;
- staging backup/restore evidence;
- staging API `/health` and `/version` checks;
- staging frontend smoke check;
- monitoring alert test evidence;
- rollback evidence.

## Safety

The staging drill does not add or enable:

- WABA send endpoint;
- Meta API call;
- live LLM call;
- scraping;
- personal WhatsApp QR automation;
- secrets in repo;
- old UIOS runtime dependency.

Current supported readiness remains `FRIENDLY_PILOT_READY`, not `PAID_BRANCH_PILOT_READY`.
