# 12 — Operations Runbook and Support Plan

Date: 2026-05-21

## Operating model

UIOS Property Command Center is not just software. It is an implemented operating system for a property branch/team. Support must include onboarding, data quality, WABA health, dashboard reviews, and manager training.

## Onboarding phases

### Phase 1 — Discovery

Collect:

- company name;
- branches;
- agent list;
- lead sources;
- WABA status;
- website/portal status;
- current CRM/spreadsheets;
- listing sources;
- buyer-request sources;
- sold evidence sources;
- ad spend/export method;
- survey workflow;
- manager reporting workflow.

### Phase 2 — Data audit

Produce audit report:

- CRM row count;
- duplicate phones;
- missing phone;
- missing area;
- missing budget;
- missing next action;
- listing count;
- buyer request count;
- sold comp count;
- WABA pending review;
- source attribution coverage;
- import freshness.

### Phase 3 — Pilot setup

Set up:

- org/branch/users;
- roles;
- WABA inbound or manual inbox;
- import folders;
- dashboard;
- lead assignment rules;
- action SLA;
- manager report.

### Phase 4 — Training

Train:

- agents: daily action, lead drawer, match, survey, done;
- branch manager: leakage dashboard, assignment, SLA, reports;
- admin/VA: imports, data cleanup, staging review;
- owner/HQ: branch health, source quality, ROI.

### Phase 5 — Stabilization

First 30 days:

- weekly check-in;
- import health review;
- WABA pending review review;
- data quality fixes;
- manager adoption check;
- agent compliance check;
- roadmap next step.

## Daily operations

### Agent daily routine

1. Open Today view.
2. Clear WABA pending review.
3. Handle P1/P2 leads.
4. Check survey reminders.
5. Match buyer requests to listings.
6. Mark done/snooze/nurture.
7. Add notes after calls/surveys.

### Manager daily routine

1. Open branch dashboard.
2. Review no-next-action leads.
3. Review overdue by agent.
4. Review WABA pending review.
5. Review survey today/tomorrow.
6. Check top matches/deal radar.
7. Assign coaching actions.

### Weekly HQ routine

1. Review branch leaderboard.
2. Review ad source quality.
3. Review survey funnel.
4. Review buyer demand vs listing supply.
5. Review sold-comps/deal radar.
6. Decide next operational fix.

## Support tiers

### Basic maintenance

- bug fixes;
- dashboard health;
- import support;
- monthly report;
- email/WhatsApp support.

### Growth support

- weekly manager review;
- WABA/source tuning;
- data QA;
- report customization;
- agent adoption coaching.

### Enterprise support

- SLA;
- dedicated success manager;
- quarterly business review;
- custom integrations;
- security reviews;
- support access audit.

## Incident runbooks

### WABA webhook down

1. Check Meta app status.
2. Check webhook endpoint health.
3. Check signature errors.
4. Check tenant phone number id mapping.
5. Switch to manual fallback/import if needed.
6. Record incident and missed event risk.

### Manual send blocked

1. Check policy.
2. Check do-not-contact.
3. Check 24h window/template requirement.
4. Check WABA token/phone id.
5. Check role permission.
6. Check audit write path.
7. Do not bypass. Resolve root cause.

### Data import failed

1. Inspect preview report.
2. Check source hash.
3. Check parser errors.
4. Check duplicate counts.
5. Do not apply if failed.
6. Fix parser/config or mark unsupported.

### Dashboard stale

1. Check read model generated_at.
2. Check source file timestamps.
3. Rebuild dashboard data.
4. Check action ledger validity.
5. If action data invalid, hide next actions and repair ledger.

### Wrong lead assignment

1. Check routing rule.
2. Check source evidence.
3. Check branch/agent availability.
4. Reassign with audit.
5. Update rule if recurring.

## Customer success QBR template

Monthly/quarterly report:

- leads captured;
- pending review trend;
- no-next-action trend;
- overdue follow-up trend;
- survey booked/done trend;
- source quality;
- agent SLA leaderboard;
- match usage;
- data quality issues;
- recommended next fixes.

## Data QA as paid service

Data quality is a permanent feature, not invisible engineering work.

Offer paid Data QA:

- duplicate listing cleanup;
- stale listing detection;
- buyer request cleanup;
- sold comp validation;
- area alias tuning;
- import parser tuning;
- branch data hygiene training.

## Offboarding

When customer leaves:

- export data;
- revoke WABA/Meta credentials;
- disable users;
- delete/anonymize per contract;
- preserve audit as required;
- confirm data deletion/retention in writing.

## Pilot readiness check

Run from repo root:

```bash
./scripts/pilot_readiness_check.sh
```

The script checks required docs, route registration, absence of outbound-looking FastAPI send routes, tests, frontend typecheck/build, migration files, Alembic head, DB availability, Docker availability, seed ability, backup/restore, obvious secrets, and old UIOS runtime dependency.

Outputs:

```text
results/pilot_readiness/latest.json
results/pilot_readiness/latest.md
```

Verdicts:

- `NOT_READY`: tests/build/safety/readiness checks fail.
- `INTERNAL_DEMO_READY`: tests/build/safety pass, but Docker/Postgres/migration/seed are not verified.
- `FRIENDLY_PILOT_READY`: DB, migration, seed, backup/restore, Docker/config, docs, and safety checks pass.
- `PAID_BRANCH_PILOT_READY`: not allowed until durable deployment, support, onboarding, and monitoring are verified for a real pilot client.

If Docker is missing, install Docker Desktop or run the same checks in a clean environment with Docker available. Do not claim Docker/Postgres verification from local unit tests.

If Postgres is unavailable, check whether Docker services are running, verify `DATABASE_URL`, and rerun the readiness check. Do not run seed against an unknown DB.

## Deployment readiness check

Run from repo root:

```bash
./scripts/deployment_readiness_check.sh
```

The script checks:

- required deployment/support/monitoring docs;
- Docker image policy pinned to verified tags;
- `docker compose config`;
- DB connection;
- Alembic current revision;
- demo seed;
- Postgres smoke check;
- backup;
- restore;
- restore count verification;
- forbidden outbound-looking FastAPI route paths;
- obvious secrets;
- paid-pilot gate status.

Output:

```text
results/deployment_readiness/latest.json
results/deployment_readiness/latest.md
```

Expected Slice 10 local verdict:

```text
FRIENDLY_PILOT_READY
```

The script must not mark `PAID_BRANCH_PILOT_READY` while `docs/PAID_BRANCH_PILOT_GATE.md` remains blocked.

## Docker build health check

Use this when `make dev` or `docker compose up --build` fails during API, worker, or web image builds.

```bash
make docker-build-health
```

Equivalent direct command:

```bash
./scripts/docker_build_health_check.sh
```

The script:

- validates Compose config with quiet output so rendered env values are not stored;
- prints Docker and Compose versions;
- records the current image policy;
- builds API, worker, and web images;
- starts Postgres/Redis if needed without resetting volumes;
- verifies Postgres/Redis health;
- writes `results/docker_build/latest.json` and `results/docker_build/latest.md`.

Expected healthy verdict:

```text
DOCKER_BUILD_PASS
```

Current image policy:

- API: `python:3.12-bookworm`
- Worker: `python:3.12-bookworm`
- Web: `node:22-bookworm-slim`
- Postgres: `postgres:16-bookworm`
- Redis: `redis:7-alpine`

The root `.dockerignore` must keep local build artifacts out of the Docker context, especially `.venv`, `apps/web/node_modules`, `apps/web/.next`, `results`, `data`, `logs`, and local `.env` files.

Do not run `docker system prune --volumes`, `docker volume prune`, or `docker compose down --volumes` unless Hans intentionally wants to delete local demo DB data.

## Staging deployment drill

Slice 14 adds a fail-closed staging drill verifier. It does not deploy infrastructure by itself and does not store secrets.

Default local evidence run:

```bash
make staging-drill
```

Equivalent direct command:

```bash
./scripts/staging_deployment_drill.sh
```

Outputs:

```text
results/staging_deployment_drill/latest.json
results/staging_deployment_drill/latest.md
```

Without a chosen staging target, API URL, web URL, staging DB URL, backup artifact, and monitoring alert evidence, the expected verdict is:

```text
STAGING_DRILL_BLOCKED_EXTERNAL_TARGET
```

This is not a code failure. It means the local SaaS is still `FRIENDLY_PILOT_READY`, but paid-pilot staging evidence is incomplete.

To run against a real staging target, provide values through environment variables or CLI flags:

```bash
STAGING_TARGET_NAME=uios-vps-staging \
STAGING_API_URL=https://api-staging.example.com \
STAGING_WEB_URL=https://uios-staging.example.com \
STAGING_DATABASE_URL='postgresql+psycopg://...' \
STAGING_BACKUP_ARTIFACT=/path/to/staging-backup-evidence.dump \
STAGING_MONITORING_ALERT_EVIDENCE=/path/to/alert-test.md \
./scripts/staging_deployment_drill.sh --require-target
```

Use `infra/deploy/staging.env.example` only as a key template. Store real values in the staging provider secret manager or an untracked server-local env file. Never commit staging secrets.

The drill checks:

- required deployment/support docs;
- staging env template keys;
- FastAPI route safety;
- obvious secret scan;
- old UIOS runtime dependency scan;
- staging API `/health` and `/version` if URL is supplied;
- staging web reachability if URL is supplied;
- staging DB reachability if `STAGING_DATABASE_URL` is supplied;
- staging Alembic current-at-head if `STAGING_DATABASE_URL` is supplied;
- backup artifact evidence if supplied;
- monitoring alert evidence if supplied.

The drill intentionally caps readiness at `FRIENDLY_PILOT_READY` and never marks paid-pilot readiness by itself.

## Paid pilot gate check

Slice 15 adds a repo-local evidence tracker and fail-closed gate checker for paid branch pilot readiness.

Run:

```bash
make paid-pilot-gate-check
```

Equivalent direct command:

```bash
./scripts/paid_pilot_gate_check.sh
```

Outputs:

```text
results/paid_pilot_gate/latest.json
results/paid_pilot_gate/latest.md
```

The checker verifies:

- paid-pilot gate docs/templates exist;
- evidence tracker includes required rows;
- FastAPI route registry has no outbound-looking send path;
- obvious secret scan passes;
- old UIOS runtime dependency scan passes for `apps/` and `packages/`;
- missing evidence keeps the gate blocked.

Expected current verdict:

```text
PAID_PILOT_GATE_BLOCKED
```

Use strict mode when validating actual paid-pilot promotion:

```bash
./scripts/paid_pilot_gate_check.sh --require-ready
```

Strict mode exits nonzero until staging, monitoring, support, onboarding, DPA, billing, MFA/SSO waiver or implementation, and external security review evidence are resolved.

Template docs:

- `docs/PAID_PILOT_DPA_DATA_POLICY_TEMPLATE.md`
- `docs/BILLING_PAYMENT_OPERATIONS_PLAN.md`
- `docs/AUTH_MFA_SSO_WAIVER_TEMPLATE.md`
- `docs/EXTERNAL_SECURITY_REVIEW_CHECKLIST.md`
- `docs/PAID_PILOT_SUPPORT_ASSIGNMENT_TEMPLATE.md`
- `docs/PAID_PILOT_GATE_EVIDENCE.md`

## Monitoring alert drill

Run:

```bash
make monitoring-alert-drill
```

Outputs:

```text
results/monitoring_alert_drill/latest.json
results/monitoring_alert_drill/latest.md
```

Expected local verdict:

```text
MONITORING_ALERT_DRILL_LOCAL_PASS_EXTERNAL_ALERT_BLOCKED
```

The local drill proves repo-local health and safety checks plus a synthetic alert payload. It does not prove paid-pilot monitoring until strict external mode passes:

```bash
MONITORING_DRILL_API_URL=https://api-staging.example.com \
MONITORING_DRILL_WEB_URL=https://uios-staging.example.com \
MONITORING_ALERT_EVIDENCE=/path/to/alert-evidence.md \
./scripts/monitoring_alert_drill.sh --require-external
```

Strict mode requires a real external API URL, web URL, and alert evidence file.

## Docker image policy

Pinned local/staging baseline:

- `postgres:16-bookworm`
- `redis:7-alpine`

These images are pinned because Slice 9 verified the floating `postgres:16` and `redis:7` tags failed in the local Docker Desktop state, while the pinned variants passed health checks, migrations, seed, backup, restore, and readiness checks.

Image upgrade procedure:

1. Change image tag intentionally.
2. Run `docker compose config`.
3. Start Postgres/Redis.
4. Run Alembic migration.
5. Run `make seed-demo`.
6. Run backup/restore verification.
7. Run `./scripts/pilot_readiness_check.sh`.
8. Run `./scripts/deployment_readiness_check.sh`.

Do not upgrade images as incidental cleanup during unrelated feature work.

## Demo without live WABA

The MVP demo uses receive-only WABA dev ingest:

```bash
curl -X POST http://localhost:8000/waba/webhook/dev-ingest \
  -H 'Content-Type: application/json' \
  -H 'X-Organization-Id: 00000000-0000-0000-0000-000000000001' \
  -H 'X-Actor-Id: 00000000-0000-0000-0000-000000000101' \
  -d '{"body":"Ada rumah Mulyosari budget 1.5M?"}'
```

Then show `/waba-inbox`, deterministic lead summary, draft creation, approval, and audit log. No live Meta API call is required. Approval does not send a message.

## Verify no send endpoint

The readiness script scans actual FastAPI route paths. Manual check:

```bash
PYTHONPATH=packages/property_core:apps/api .venv/bin/python - <<'PY'
from app.main import app
print([route.path for route in app.routes if "send" in route.path.lower()])
PY
```

Expected result:

```text
[]
```

Do not scan docs text for this check because future policy docs may describe blocked send behavior.

## Demo seed and reset

If DB is reachable:

```bash
make seed-demo
```

Seed creates the demo organization, branches, users, contacts/leads, listings, buyer requests, tasks, WABA conversations/messages, approval drafts, sold comps, and import sample rows.

Reset for local Docker/Postgres:

```bash
make reset-db
make seed-demo
```

Do not run reset against any customer or production database.

## Pilot data collection

Before pilot import, collect:

- user list and roles;
- lead sources;
- sample listings;
- sample buyer/renter requests;
- sold-comp evidence;
- source evidence fields such as `source_message_key`, `source_chat`, `source_timestamp`, `raw_post_text`, `import_batch_id`, and `source_hash`;
- consent and no-scraping agreement.

Use supervised preview/commit only. Do not automate WhatsApp exports or scrape WhatsApp Web.

## Backup and restore

Local demo backup/restore is now scripted:

```bash
./scripts/postgres_smoke_check.sh
./scripts/backup_postgres_demo.sh
./scripts/restore_postgres_demo.sh
./scripts/verify_postgres_restore.sh
```

Safety rules:

- scripts operate only through the local Docker Compose Postgres service;
- restore defaults to disposable database `uios_property_restore_check`;
- restore refuses database names that do not end with `_restore_check`;
- never run destructive reset or restore against unknown customer or production DBs.

Latest Slice 9 drill:

- backup artifact created under `results/postgres_backups/`;
- restored into `uios_property_restore_check`;
- source and restore counts matched for organizations, branches, users, contacts, leads, listings, buyer requests, messages, approvals, sold comps, import jobs, import files, and import rows.

Remaining paid-pilot work:

- choose production/staging backup destination;
- define retention policy;
- run restore in the target deployment environment;
- assign support owner and escalation path;
- verify monitoring/logging around backup failures.

## Commercial SaaS Control Plane Operations

Slice 12 adds a KAIROS control-plane foundation for multi-tenant commercial operation.

### Super admin

Super-admin routes require:

```text
X-Platform-Admin-Id
```

Current implementation is a dev-header foundation, not production SSO. Missing platform admin context fails closed.

Use super-admin for:

- organization registry;
- branch registry;
- subscription status;
- usage and health;
- audited support access.

Support access must include a reason. Silent impersonation is not allowed.

### Subscription and seats

Branch subscriptions can be configured with agent seat limits such as 5, 10, 20, or 50 agents.

Rules:

- active agent seats cannot exceed `agent_seat_limit`;
- disabled/released seats free capacity;
- suspended subscriptions block new active seat assignment;
- every seat mutation is audited.

Branch managers and HQ/admin users are not counted as active agent seats unless they receive explicit active seat assignments.

### Session/device control

The current session layer includes:

- email/password login creates a hashed session row and HttpOnly cookie;
- a new login revokes the prior active session for that user;
- branch admins can force logout users in their branch;
- login/session events are recorded.
- CSRF is required for unsafe cookie-auth requests.

Session cleanup:

```bash
PYTHONPATH=packages/property_core:apps/api .venv/bin/python scripts/session_cleanup.py
PYTHONPATH=packages/property_core:apps/api .venv/bin/python scripts/session_cleanup.py --apply
```

Dry-run is the default. Use `--apply` only in a clearly local/staging environment.

### Password reset and invites

Friendly-pilot recovery is manual-copy only, with auditable auth email delivery events:

- `POST /auth/request-password-reset`
- `POST /auth/confirm-password-reset`
- `POST /branch-admin/users/invite`
- `GET /branch-admin/invites`
- `GET /branch-admin/auth-email-events`
- `POST /branch-admin/invites/{invite_id}/revoke`
- `POST /auth/accept-invite`

Rules:

- raw reset/invite tokens are returned once only in local/friendly-pilot mode;
- token hashes are stored, never raw tokens;
- `auth_email_delivery_events` records reset/invite delivery status with redacted previews;
- no live email is sent until an email provider is explicitly implemented, configured, and tested;
- agent invites check available seat capacity;
- accepting an agent invite assigns a seat if capacity remains;
- revoked, expired, or reused tokens fail closed.

Review delivery events:

```bash
curl -H "X-Organization-Id: <org-id>" \
  -H "X-Actor-Id: <branch-manager-or-hq-user-id>" \
  -H "X-Branch-Id: <branch-id>" \
  http://localhost:8000/branch-admin/auth-email-events
```

Paid pilot still requires live email delivery evidence or a signed waiver, plus MFA rollout/recovery policy, SSO decision or waiver, and security review.

### WABA branch config

WABA branch config maps `phone_number_id` to tenant and branch.

MVP policy:

- receive-only/dev-ingest only;
- unknown phone number ID fails closed;
- `outbound_enabled` remains false;
- no personal WhatsApp QR;
- no Meta API call;
- no send endpoint.

### Round-robin routing

Lead routing is sequential round-robin and respects:

- active agent seat assignment;
- active user status;
- agent availability;
- optional max open leads per agent.

If no eligible agent exists, the system creates an `UNASSIGNED_NO_ELIGIBLE_AGENT` assignment event rather than guessing.

### Branch performance metrics

Metrics include:

- leads assigned per agent;
- open leads per agent;
- assignment status counts;
- WABA/routing counts;
- action outcomes;
- SLA buckets.

Because live sent replies do not exist yet, timing metrics must be labeled as `first_agent_action_time` or `first_draft_time`, not `first_reply_sent_time`.

## Non-Negotiable Guardrails

These rules are inherited from UIOS and must remain true in every implementation slice:

1. **No hidden autonomous outbound.** The system may draft, rank, summarize, recommend, queue, and notify. It must not send client-facing outbound messages without explicit operator-approved policy and auditable human action.
2. **Human-approved WABA behavior.** WABA manual send may exist, but it must be gated by operator token, explicit manual action, WABA policy checks, audit log, do-not-contact protection, and message-window/template rules.
3. **Local-first lineage remains valuable.** The SaaS edition may become cloud-hosted, but every data mutation still needs traceable lineage, backup/restore behavior, audit artifacts, and safe rollback.
4. **Property-only productization.** For company SaaS, remove affiliate, insurance, trading, and luggage from the product surface. They stay in the private UIOS master system, not in the agency product.
5. **No scraping or unofficial WhatsApp access.** Enterprise lead intake must use official WABA/Meta paths. WhatsApp/Telegram export ingestion can be used as supervised backfill/import, not as a stealth automation channel.
6. **No valuation guarantee.** Sold-comps, land-price, below-market, and deal-radar outputs are decision support only. They are not legal appraisal, not guaranteed market value, and must remain explainable.
7. **Fail closed.** Missing configuration, missing tenant identity, stale imports, invalid action ledgers, unknown schemas, conflicting listing evidence, or failed policy checks must block writes/sends rather than guessing.
8. **Codex must preserve existing runtime boundaries.** Do not mutate production CSVs, WABA files, approval queue, or runtime configs unless the implementation slice explicitly says to and requires dry-run + backup + acceptance checks.
