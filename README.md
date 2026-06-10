# UIOS Property Command Center SaaS

Greenfield enterprise SaaS foundation for Indonesian property agencies and developer sales teams. It productizes the local UIOS Property Command Center into a multi-tenant CRM, matching, WABA inbox, approval, and manager dashboard system.

This repo is separate from the live local UIOS runtime. The reference repo at `/Users/hanschristavian/unified-income-os` is read-only unless Hans explicitly says otherwise.

## MVP Scope

- Multi-tenant organization, branch, user, role, and membership model.
- Property CRM core: contacts, leads, lead events, scores, sources, notes, status, next action.
- Listings and buyer/renter requests.
- Deterministic buyer-to-listing matching with explainable scoring.
- Tasks, appointments, manager dashboard, and HQ dashboard.
- Receive-only WABA inbox model with message drafts and approval queue.
- Supervised import/backfill for listings, buyer requests, leads, and sold comps.
- Sold-comps value checks and deal radar.
- Branch/HQ analytics rollups.
- Agent action workflow parity: due/overdue actions, WABA needs-reply actions, done/snooze/nurture/suppress state, and "why am I seeing this" payloads.
- Commercial SaaS control-plane foundation for KAIROS: platform admins, organizations, branches, subscriptions, agent seats, sessions, receive-only WABA branch config, round-robin routing, and branch performance metrics.
- Production-auth foundation: email/password login, Argon2id password hashing, HttpOnly cookie sessions, server-side session validation, CSRF for unsafe cookie-auth requests, single-active-session enforcement, and tested branch/super-admin RBAC.
- Auth abuse/recovery foundation: failed-login and reset rate-limit events, password reset request/confirm, branch-admin invite/accept/revoke, and session cleanup.
- Auth email delivery foundation: reset/invite delivery events, redacted previews, branch-admin event review, and fail-closed provider status. Live email sending remains disabled.
- Authenticator-app MFA foundation: TOTP setup, MFA login challenge, hashed single-use recovery codes, and account-security UI.
- Deterministic WABA lead summary and suggested reply generation, still draft-only.
- Indonesian user-facing localization for the web app demo surfaces and friendly pilot packet, with technical/API terms intentionally preserved where useful.
- Audit logs for meaningful write/action paths.
- Deterministic property parsing helpers in `packages/property_core`.

## Safety Defaults

- No autonomous client messaging.
- No WABA send endpoint in MVP.
- No unofficial WhatsApp scraping.
- No live LLM calls.
- No secrets in repo.
- Tenant context is required for tenant data access.
- Writes are audited.

## Local Commands

```bash
make boot-check
make saas-boot-check
make saas-health-check
make saas-health-strict
make docker-build-health
make localization-check
make test
make seed-demo
make dev
./scripts/pilot_readiness_check.sh
./scripts/deployment_readiness_check.sh
./scripts/run_feature_backtest.sh
./scripts/run_control_plane_backtest.sh
```

`make dev` uses Docker Compose for Postgres, Redis, API, worker, and web services. If Docker is not installed, `make boot-check` reports that clearly.

Docker image policy:

- API is pinned to `python:3.12-bookworm`.
- Worker is pinned to `python:3.12-bookworm`.
- Web is pinned to `node:22-bookworm-slim`.
- Postgres is pinned to `postgres:16-bookworm`.
- Redis is pinned to `redis:7-alpine`.

These tags are pinned because local Docker Desktop showed image/layer instability with floating/slim defaults. Slice 9 verified the Postgres/Redis pinned variants, and the Docker build hardening pass verified the API/worker/web bookworm variants. The repo root `.dockerignore` excludes local virtualenvs, `node_modules`, `.next`, reports, logs, data, and local env files so Docker build context stays small.

## Local Dev Start

1. Copy `.env.example` to a local `.env` only if you need to override defaults. Do not put real secrets in repo files.
2. Run `make boot-check`.
3. If Docker is available, run `make dev`.
4. In another shell, run `make seed-demo` after the database is reachable.
5. Open the web app at `http://localhost:3000` and the API health endpoint at `http://localhost:8000/health`.

For a non-Docker smoke test, the Python and frontend test suites use local test databases and do not require external cloud services.

## Docker Build Health

If `make dev` or `docker compose up --build` fails while building API, worker, or web images, run the non-destructive Docker build health check:

```bash
make docker-build-health
```

Direct command:

```bash
./scripts/docker_build_health_check.sh
```

The script validates Compose config, prints the current image policy, builds API/worker/web images, ensures Postgres and Redis are up, checks their health, and writes:

```text
results/docker_build/latest.json
results/docker_build/latest.md
```

Safe rebuild command:

```bash
docker compose build --no-cache api worker web
docker compose up -d postgres redis
```

Do not run `docker system prune --volumes` or `docker compose down --volumes` unless you intentionally want to delete the local demo Postgres volume.

## SaaS-Native Health Checks

This repo does not call the old UIOS health scripts from `/Users/hanschristavian/unified-income-os`. The old UIOS repo remains reference-only.

Use the SaaS-native checks instead:

```bash
make saas-boot-check
make saas-health-check
make saas-health-strict
```

Direct commands:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/saas_boot_check.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/saas_runtime_health_check.py --output results/health/saas_runtime_health_latest.json
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/saas_runtime_health_check.py --strict
```

System `python3` may not have project dependencies such as FastAPI installed. The repo-local `.venv/bin/python` is the source of truth for API imports, route checks, and targeted health tests.

Default health-check mode treats Docker and Postgres unavailability as environment warnings. Use `--require-db` or `--require-docker` only when that slice explicitly requires those dependencies.

## Test And Verification

```bash
make localization-check
make test
npm --prefix apps/web run typecheck
npm --prefix apps/web run build
./scripts/pilot_readiness_check.sh
```

`scripts/pilot_readiness_check.sh` reports local blockers clearly, including missing Docker/Postgres or no running API server.

## Current Readiness

Current verdict in this local environment:

```text
FRIENDLY_PILOT_READY
```

That means:

- tests pass;
- frontend typecheck/build pass;
- pilot demo/onboarding/success-metrics docs exist;
- source evidence, agent action queue UI, request-type handling, WABA receive-only draft/approval, imports, matching, deal radar, and analytics can be demonstrated;
- no send endpoint exists;
- no Meta API, live LLM, scraping, unofficial WhatsApp API, or old UIOS runtime dependency exists;
- Docker Compose config, live Postgres connectivity, Alembic migrations, demo seed, backup, restore, restore count verification, and deployment readiness checks passed locally.

Environment note: the default upstream `postgres:16` and `redis:7` image tags failed in this Docker Desktop state during Slice 9. The verified tags are now pinned directly in `docker-compose.yml`. A later Docker build hardening pass also pinned API/worker/web base images to bookworm variants and reduced the web Docker build context from hundreds of MB to under 1 MB by adding `.dockerignore`.

Run:

```bash
./scripts/pilot_readiness_check.sh
./scripts/deployment_readiness_check.sh
```

The script writes:

```text
results/pilot_readiness/latest.json
results/pilot_readiness/latest.md
```

`FRIENDLY_PILOT_READY` requires a verified DB path, Alembic migrations against that DB, demo seed against that DB, backup/restore verification, and the readiness script passing. `PAID_BRANCH_PILOT_READY` additionally requires a durable deployment/staging path, support owner/escalation path, onboarding completion, and monitoring/logging basics.

Deployment/support docs:

- `docs/DEPLOYMENT_STAGING_PLAN.md`
- `docs/MONITORING_AND_LOGGING_PLAN.md`
- `docs/SUPPORT_AND_ESCALATION_PLAN.md`
- `docs/PAID_BRANCH_PILOT_GATE.md`

Friendly pilot packet:

- `docs/pilot_packet/01_ONE_PAGE_PITCH.md`
- `docs/pilot_packet/02_DEMO_WALKTHROUGH.md`
- `docs/pilot_packet/03_FRIENDLY_PILOT_SCOPE.md`
- `docs/pilot_packet/04_DATA_REQUEST_TEMPLATE.md`
- `docs/pilot_packet/05_SAFETY_AND_COMPLIANCE_SUMMARY.md`
- `docs/pilot_packet/06_PRICING_OPTIONS_FOR_FIRST_PILOT.md`
- `docs/pilot_packet/07_DEMO_FEEDBACK_FORM.md`
- `docs/FRIENDLY_PILOT_NEXT_STEPS.md`

Feature backtest and demo rehearsal:

- `docs/FEATURE_BACKTEST_MATRIX.md`
- `docs/DEMO_REHEARSAL_CHECKLIST.md`
- `scripts/run_feature_backtest.sh`
- `results/feature_backtest/latest.md`
- `apps/api/app/tests/test_feature_backtest_matrix.py`
- `apps/web/e2e/friendly-pilot-demo.spec.ts`

Slice 11.5 result:

```text
FEATURE_BACKTEST_PASS
```

The feature backtest runs readiness checks, API demo workflow regression, frontend typecheck/build, route safety scans, old-UIOS dependency scans, and Playwright demo-route rehearsal. It also fixed the demo default branch context so the Agent Action Queue uses seeded branch `00000000-0000-0000-0000-000000000011`.

Indonesian localization:

- `docs/INDONESIAN_LOCALIZATION_AUDIT.md`
- `scripts/localization_check.py`
- `results/localization/latest.md`
- `scripts/export_indonesian_review_bundle.py`
- `results/localization/indonesian_review_bundle.html`
- `results/localization/indonesian_review_bundle.md`

The web demo UI and pilot packet are localized for an Indonesian branch audience. Product and technical terms such as WABA, API, tenant, lead, listing, buyer, renter, draft, approval, source evidence, and route paths remain intentional because operators and implementation teams need the same vocabulary as the system and API.

For ChatGPT or human language review, generate the clean review files with:

```bash
make localization-export
```

Slice 12 commercial control-plane foundation:

- Super-admin API and UI shell under `/super-admin`.
- Branch-admin API and UI shell under `/branch-admin`.
- Agent-seat subscriptions for 5/10/20/50 seat packages.
- Single-active-session foundation and branch force logout.
- Receive-only WABA branch config mapping by `phone_number_id`.
- Round-robin lead routing that respects active seats and availability.
- Branch performance metrics using first action/draft timing labels, not sent-reply claims.

Slice 12.5 commercial control-plane backtest and security gap audit:

- `docs/CONTROL_PLANE_BACKTEST_MATRIX.md`
- `docs/AUTH_RBAC_PRODUCTION_GAP.md`
- `docs/CONTROL_PLANE_UX_SMOKE.md`
- `scripts/run_control_plane_backtest.sh`
- `apps/api/app/tests/test_control_plane_backtest_matrix.py`
- `apps/web/e2e/control-plane.spec.ts`

Latest Slice 12.5 result before Slice 13:

```text
CONTROL_PLANE_BACKTEST_PASS_WITH_AUTH_LIMITATIONS
pass=17 warn=0 fail=0 skipped=0 browser=1
```

Slice 13 production auth/RBAC foundation:

- `docs/AUTH_RBAC_PRODUCTION_DESIGN.md`
- `docs/AUTH_RBAC_PRODUCTION_GAP.md`
- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/session`
- `GET /auth/csrf`
- `POST /auth/dev-create-user-password` for local/dev/test only
- `POST /auth/change-password`
- `/login`, `/logout`, `/account/session`, and `/account/security`

Production-mode protected control-plane access now requires session auth. Dev headers remain available only in local/dev/test mode so seed scripts and existing tests keep working.

Latest Slice 13 control-plane result:

```text
CONTROL_PLANE_BACKTEST_PASS
pass=19 warn=0 fail=0 skipped=0 browser=1 auth_limitations=0
```

This is not yet paid-pilot SaaS operations. MFA rollout policy, SSO, password reset email delivery, production rate-limit tuning, external security review, billing provider integration, staging deployment, external monitoring, named support owners, DPA/data policy, and paid-pilot rollback drills remain required.

Slice 13.5 and Slice 18 auth abuse, recovery, and email-delivery foundation:

- `docs/AUTH_ABUSE_PROTECTION_AND_RECOVERY.md`
- `docs/AUTH_EMAIL_DELIVERY_FOUNDATION.md`
- `POST /auth/request-password-reset`
- `POST /auth/confirm-password-reset`
- `POST /branch-admin/users/invite`
- `GET /branch-admin/invites`
- `GET /branch-admin/auth-email-events`
- `POST /branch-admin/invites/{invite_id}/revoke`
- `POST /auth/accept-invite`
- `scripts/session_cleanup.py`
- `/branch-admin/invites`
- `/branch-admin/auth-email-events`
- `/accept-invite`

Reset and invite tokens are manual-copy display-once only in local/friendly-pilot mode. Delivery events are recorded with redacted previews. No live production email delivery provider is configured or called yet.

This is still not paid-pilot SaaS operations. MFA/OTP rollout policy or explicit waiver, SSO decision, live production email delivery or written waiver, production rate-limit tuning, external security review, staging deployment, external monitoring, named support owners, DPA/data policy, billing/payment, and paid-pilot rollback drills remain required.

Slice 14 staging drill foundation:

```bash
make staging-drill
```

This writes:

- `results/staging_deployment_drill/latest.json`
- `results/staging_deployment_drill/latest.md`

Without a real staging target and external evidence, the expected verdict is `STAGING_DRILL_BLOCKED_EXTERNAL_TARGET`. That is not a code failure; it means paid-pilot staging proof is still missing. Use `infra/deploy/staging.env.example` as a key template only and keep real staging secrets outside the repo.

Slice 15 paid-pilot gate evidence check:

```bash
make paid-pilot-gate-check
```

This writes:

- `results/paid_pilot_gate/latest.json`
- `results/paid_pilot_gate/latest.md`

Current expected verdict is `PAID_PILOT_GATE_BLOCKED`. The checker validates paid-pilot templates, evidence tracker rows, route safety, secret scan, and old-UIOS runtime dependency scan, then stays blocked until real staging/support/DPA/billing/auth-waiver/security-review evidence is supplied.

Slice 16 monitoring alert drill:

```bash
make monitoring-alert-drill
```

This writes:

- `results/monitoring_alert_drill/latest.json`
- `results/monitoring_alert_drill/latest.md`

Current expected verdict is `MONITORING_ALERT_DRILL_LOCAL_PASS_EXTERNAL_ALERT_BLOCKED`. The local drill proves repo-local monitoring checks and synthetic alert payload safety, but paid-pilot monitoring still requires external uptime checks and captured alert evidence.

Slice 17 TOTP MFA foundation:

- `GET /auth/mfa/status`
- `POST /auth/mfa/setup/start`
- `POST /auth/mfa/setup/confirm`
- `POST /auth/mfa/verify-login`
- `POST /auth/mfa/disable`
- `/login` MFA challenge step
- `/account/security` authenticator setup/disable panel

MFA uses authenticator-app TOTP and single-use recovery codes. Recovery codes are stored only as hashes and displayed once. Paid pilot still needs a rollout decision, recovery support process, SSO decision or waiver, email delivery, staging/support/DPA/billing/security-review evidence, and external monitoring evidence.

Slice 17.5 MFA rollout and recovery drill:

```bash
make mfa-recovery-drill
```

This writes:

- `results/auth/mfa_recovery_drill/latest.json`
- `results/auth/mfa_recovery_drill/latest.md`

Current expected verdict is `MFA_RECOVERY_DRILL_LOCAL_PASS_POLICY_BLOCKED`. The local drill proves MFA docs, routes, schema markers, focused tests, no-send safety, secret scan, and old-UIOS dependency scan. Paid pilot still needs approved rollout policy, named recovery owner, SSO decision or waiver, and external security review.

## Slice 7.7 Summary

Slice 7.7 added the bridge needed before pilot readiness:

- first-class source evidence on listings, buyer requests, sold comps, contacts/leads, and import rows;
- dashboard Agent Action Queue controls for Done, Snooze, Nurture, and Suppress;
- request-type handling for `BUYER`, `RENTER`, and `UNKNOWN`;
- buyer-only request search by default;
- renter/sale mismatch blocked in deterministic matching;
- source evidence panels in listing, buyer-request, and deal-radar views.

Safety reminder: approval and action controls do not send messages. The MVP has no WABA/client outbound send endpoint.

## Read Order

1. `AGENTS.md`
2. `docs/00_START_HERE.md`
3. `docs/01_MASTERPLAN.md`
4. `docs/02_PRD.md`
5. `docs/03_ARCHITECTURE.md`
6. Slice-specific docs and code.

## Known Limitations

- Not production yet.
- Docker/Postgres may be unavailable on a local machine; the readiness script reports that as a local blocker.
- Docker images are pinned to known-good API/worker/web/Postgres/Redis variants. Any image upgrade must rerun Docker build health, migration, seed, backup/restore, pilot readiness, and deployment readiness checks.
- WABA is receive-only/dev-ingest in the MVP.
- There is no outbound send endpoint.
- Approval updates draft state only; it does not send.
- No Meta API call is implemented.
- No live LLM call is implemented.
- Imports are supervised JSON/text paste flows, not scraping.
- File upload UI is planned; current import MVP uses JSON/text payloads.
- Payment, billing, production deployment, and live WABA send are out of scope for this pass.
- Platform-admin auth now supports protected session auth for platform roles, and authenticator-app MFA foundation plus local recovery drill exist. Production SSO and approved organization-wide MFA rollout policy are not implemented.
- Live password reset and invite email delivery are not configured; current recovery is manual-copy pilot mode with auditable delivery events.
- Dev-header auth remains local/dev/test only.
- Subscription and seat logic exists, but billing/payment collection is not integrated.
- Backup/restore has been tested against the local demo Postgres DB, but staging deployment drills, production backup policy, support assignment, and monitoring alert tests remain paid-pilot work.
- Slice 14 staging drill tooling exists, but a real staging target, staging DB migration/seed, staging backup/restore, and monitoring alert evidence are still external paid-pilot blockers.
- Slice 15 paid-pilot gate evidence templates/checker exist, but real client-specific signed/approved evidence remains missing.
- Slice 16 monitoring alert drill exists, but external alert provider evidence is still missing.
- The database schema now includes first-class old UIOS source fields for listings, buyer requests, sold comps, contacts/leads, and import rows. Full old chat-export classifier breadth is still out of scope; imports remain supervised preview/commit only.
- Playwright browser route rehearsal passes for the friendly-pilot demo routes, but a final human visual pass is still recommended before the prospect call.

## Current Status

See `docs/CURRENT_MVP_STATUS.md` for slice-by-slice status, verification commands, and the current pilot readiness verdict.
