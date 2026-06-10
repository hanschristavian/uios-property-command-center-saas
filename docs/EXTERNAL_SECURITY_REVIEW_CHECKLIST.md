# External Security Review Checklist

Date: 2026-05-31

Status: Checklist only. External review not completed.

## Scope

Minimum external review before paid branch pilot:

- auth/session/CSRF;
- RBAC and tenant isolation;
- branch scoping;
- invite/password reset flow;
- rate limiting;
- WABA receive-only policy;
- route safety/no-send guarantee;
- source evidence/raw text handling;
- audit log coverage;
- backup/restore handling;
- secret storage/deployment config.

## Review Evidence Required

| Evidence | Status | Notes |
|---|---|---|
| Reviewer name/company | PENDING | TBD |
| Review date | PENDING | TBD |
| Tested commit/artifact | PENDING | This repo is not a git checkout locally, so capture checksum/archive if needed |
| Findings report | PENDING | Store outside repo if sensitive |
| Critical/high findings fixed or accepted | PENDING | Required before paid pilot |
| Retest evidence | PENDING | Required for fixed critical/high findings |

## Internal Pre-Review Commands

```bash
make saas-boot-check
make saas-health-check
make test
npm --prefix apps/web run typecheck
npm --prefix apps/web run build
./scripts/pilot_readiness_check.sh
./scripts/deployment_readiness_check.sh
./scripts/run_control_plane_backtest.sh
make staging-drill
```

## Non-Negotiable Safety Checks

- no WABA send endpoint;
- no Meta API call;
- no live LLM call;
- no WhatsApp scraping;
- no personal WhatsApp QR automation;
- no secrets in repo;
- no old UIOS runtime dependency;
- missing tenant fails closed;
- missing approval blocks outbound.

## Gate Rule

Paid pilot remains blocked until review evidence exists or a written risk acceptance explicitly waives external review for a limited pilot.

