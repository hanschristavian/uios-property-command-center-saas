# Program Health Check Report

- generated_at: `2026-05-31T13:40:30Z`
- verdict: `NOT_RUNNING`
- readiness verdict from current checks: `INTERNAL_DEMO_READY`
- paid branch pilot ready: `false`

## What Is Running Well

- API imports successfully through `.venv/bin/python`.
- Property core imports successfully.
- FastAPI route registry loads with `116` routes.
- Required core API routes are present, except exact base `/super-admin` and `/branch-admin` API paths; their route groups exist through subroutes.
- No forbidden outbound-looking FastAPI route was found.
- No old UIOS runtime dependency was found in `apps/` or `packages/`.
- Secret scan did not find non-empty real token values; `.env` token fields are empty.
- `make test` passed with `37` property-core tests and `106` API tests.
- Frontend typecheck passed.
- Frontend production build passed.
- Focused auth/RBAC/session/CSRF tests passed with `31` tests.
- Paid-pilot gate checker still blocks paid-pilot promotion as expected.
- MFA recovery drill passes locally while remaining policy-blocked as expected.

## What Is Not Running

- Docker daemon is unavailable.
- Postgres is unavailable.
- Redis is unavailable.
- No persistent API server is listening on `8000` or `8010`.
- No persistent web server is listening on `3000`.
- Alembic current revision cannot be checked because DB is unavailable.
- Seed, backup, and restore cannot run because DB is unavailable.

## Frontend Route Smoke

A temporary API server and temporary web server were started on non-conflicting ports and stopped after the check.

Result:

- 24 requested frontend routes returned HTTP `200`.
- DB-backed pages rendered blocked API states because Postgres is unavailable.
- Existing Playwright/browser runtime is unavailable, so manual browser QA remains required.

## Readiness Script Results

| Check | Result |
|---|---|
| `make saas-boot-check` | `PASS_WITH_ENV_WARNINGS`, DB unavailable |
| `make saas-health-check` | `PASS_WITH_ENV_WARNINGS`, DB unavailable |
| `./scripts/pilot_readiness_check.sh` | `INTERNAL_DEMO_READY`, `PASS=22 WARN=3 FAIL=0` |
| `./scripts/deployment_readiness_check.sh` | `NOT_READY`, `PASS=13 WARN=0 FAIL=4` |
| `./scripts/run_control_plane_backtest.sh` | `CONTROL_PLANE_BACKTEST_FAIL`, `PASS=17 WARN=1 FAIL=2` |
| `./scripts/run_feature_backtest.sh` | `FEATURE_BACKTEST_FAIL`, `PASS=11 WARN=1 FAIL=2` |
| `./scripts/staging_deployment_drill.sh` | `STAGING_DRILL_BLOCKED_EXTERNAL_TARGET`, `PASS=6 WARN=8 FAIL=0` |
| `make paid-pilot-gate-check` | `PAID_PILOT_GATE_BLOCKED`, `PASS=6 WARN=1 FAIL=0` |
| `make mfa-recovery-drill` | `MFA_RECOVERY_DRILL_LOCAL_PASS_POLICY_BLOCKED`, `PASS=9 WARN=1 FAIL=0 SKIP=0` |

## Safety Status

No unsafe route or integration was found:

- no WABA send endpoint;
- no Meta API send route;
- no live LLM route;
- no scraping route;
- no WhatsApp Web or QR automation route;
- no old UIOS runtime dependency;
- no raw reset/invite/session/CSRF token persistence detected beyond hashed storage and display-once local/dev token responses.

The old UIOS repo was not touched by this check.

## Safe To Demo?

Not right now from this local runtime. The code passes tests and can start temporary API/web servers, but the real local runtime is not up and DB-backed pages are blocked because Postgres is unavailable.

After Docker/Postgres/Redis are running again and readiness scripts return to `FRIENDLY_PILOT_READY`, it should be safe for a supervised friendly-pilot demo.

## Safe For Paid Pilot?

No.

Paid-pilot blockers remain:

- staging deployment evidence missing;
- external monitoring evidence missing;
- named primary/backup support owners missing;
- client onboarding sign-off missing;
- DPA/data policy approval missing;
- billing/payment operating approval missing;
- MFA/SSO rollout or waiver incomplete;
- live auth email provider evidence or waiver missing;
- external security review missing.

## Exact Next Recommended Action

Start Docker Desktop/daemon and restore local services, then rerun:

```bash
make saas-boot-check
make saas-health-check
./scripts/pilot_readiness_check.sh
./scripts/deployment_readiness_check.sh
./scripts/run_feature_backtest.sh
./scripts/run_control_plane_backtest.sh
```

Do not implement another slice until the local runtime is healthy again.

