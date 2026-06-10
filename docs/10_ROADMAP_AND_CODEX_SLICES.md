# 10 — Implementation Roadmap and Codex Slices

Date: 2026-05-21

## SaaS Build Slices

### Slice 0 — Repo, docs, skeleton

Acceptance: root operating files exist, docs `00` through `14` exist, and no file in `/Users/hanschristavian/unified-income-os` is modified. Test with `make boot-check`.

### Slice 1 — Backend data model

Acceptance: SQLAlchemy models and Alembic migration cover organizations, branches, users, memberships, contacts, leads, listings, buyer requests, matches, sold comps, conversations, messages, drafts, WABA events, tasks, appointments, approvals, audit logs, imports, area aliases, and area momentum. Tenant helpers fail closed.

### Slice 2 — Property core parsers

Acceptance: deterministic Indonesian budget parsing, area normalization, listing parsing, buyer/renter request parsing, sold-comp value checks, matching helpers, and outbound safety checks exist with unit tests.

### Slice 3 — Matching MVP

Acceptance: buyer requests match listings by budget overlap, area, property type, and basic spec fit. Explanations are structured and no AI is required.

### Slice 4 — Dashboard MVP

Acceptance: Next.js routes exist for dashboard, leads, listings, buyer requests, matches, WABA inbox, approvals, manager, and HQ. Pages call typed API helpers and do not present fake sent states.

### Slice 5 — WABA inbox MVP

Acceptance: dev ingest stores inbound message records, conversation view exists, drafts can be generated, and no send endpoint exists.

### Slice 6 — Approval queue

Acceptance: drafts can be submitted for approval, approvals can approve/reject, and approval still does not send a message.

### Slice 7 — Manager dashboard

Acceptance: manager payload exposes leads by stage, overdue follow-ups, surveys today, agent workload, top match opportunities, and blocked items. HQ payload exposes branch comparison and pipeline summary placeholders.

### Slice 7.5 — UIOS Core Logic Parity Layer

Acceptance:

- old UIOS property files and tests inspected read-only;
- `docs/audits/UIOS_CORE_PORT_MAP.md` exists;
- parity fixtures exist under `tests/fixtures/uios_parity/`;
- parity tests pass for budget parsing, area normalization, listing parsing, buyer/renter request parsing, matching, sold-comp value checks, and search behavior;
- search behavior gaps and intentional SaaS differences are documented;
- SaaS code does not import `/Users/hanschristavian/unified-income-os` at runtime;
- no file in `/Users/hanschristavian/unified-income-os` is mutated.

### Slice 7.6 — Agent Workflow Parity Layer

Acceptance:

- old UIOS workflow config, code, and tests are inspected read-only;
- `docs/audits/UIOS_AGENT_WORKFLOW_PARITY_AUDIT.md` exists;
- fuller old area alias and fallback configs are copied into SaaS package data;
- area normalization and search load package-local config instead of reading old UIOS at runtime;
- next-best-action/action-state helpers and service exist;
- `GET /agent/actions/today` and done/snooze/nurture/suppress endpoints exist and are tenant/branch safe;
- WABA lead summary and deterministic suggested reply are ported;
- WABA draft generation remains draft-only and no send endpoint is added;
- search parity is strengthened for area/budget/macro/fallback/full-context workflows;
- import preview handles listing text, buyer request text, sold-comp text, and lead text with evidence and duplicate guard;
- end-to-end agent workflow test passes without live WABA, Meta API, LLM, scraping, or old UIOS runtime;
- no file in `/Users/hanschristavian/unified-income-os` is mutated.

### Slice 7.7 — Source Evidence + Agent Action UI Bridge

Acceptance:

- listings, buyer requests, sold comps, contacts/leads, and import rows have first-class optional source-evidence columns;
- Alembic migration exists for source evidence and `request_type`;
- supervised import preview/commit stores `source_message_key`, raw text, import batch id, hashes, duplicate/repost/suppression keys, and sold-comp fingerprints where available;
- sold-comp imports remain separate from active listings;
- list endpoints expose evidence summaries without dumping raw text, while detail endpoints can return raw source text;
- buyer-request search is buyer-only by default, supports explicit renter search, and includes `UNKNOWN` only when requested;
- renter requests do not match sale-only listings by default;
- frontend dashboard exposes `/agent/actions/today` with Done, Snooze 7d, Snooze 30d, Nurture 90d, and Suppress controls;
- manager dashboard includes action leakage summary;
- listing, buyer-request, and deal-radar views show compact source-evidence sections;
- no outbound send endpoint, Meta API call, live LLM call, scraping, or old UIOS runtime dependency is added;
- backend tests, property-core tests, frontend typecheck, and frontend build pass before Slice 8 starts.

### Slice 8 — Pilot Readiness Package

Acceptance:

- `scripts/pilot_readiness_check.sh` exists and produces a clear verdict;
- `docs/READINESS_VERDICT_POLICY.md` exists;
- pilot demo, onboarding checklist, success metrics, pricing/GTM, operations runbook, and current status docs are updated;
- readiness report artifacts are written under `results/pilot_readiness/`;
- `docs/SLICE_8_READINESS_REPORT.md` exists;
- no outbound send endpoint exists;
- no obvious real secrets are in the repo;
- no old UIOS runtime dependency exists;
- no old UIOS repo mutation occurs;
- tests and frontend typecheck/build pass;
- Docker/Postgres status is reported honestly;
- DB/migration/seed are not faked;
- verdict is capped at `INTERNAL_DEMO_READY` when Docker/Postgres are not verified.

### Slice 9 — Postgres/Docker + Backup/Restore Verification

Acceptance:

- Docker is installed or a clean equivalent environment is used;
- `docker compose config` passes;
- Postgres starts and is reachable;
- Alembic migrations run against Postgres;
- demo seed runs against Postgres;
- backup artifact is created;
- restore is tested from that backup;
- readiness script can move from `INTERNAL_DEMO_READY` to `FRIENDLY_PILOT_READY` if all other checks pass;
- support/deployment evidence remains required before any `PAID_BRANCH_PILOT_READY` verdict.

Status: COMPLETE on 2026-05-22 for the local demo environment. Container creation used a temporary local override with `postgres:16-bookworm` and `redis:7-alpine` because the default upstream tags failed in this Docker Desktop state. The repo Docker config was not modified.

### Slice 10 — Deployment/Support/Monitoring Readiness

Acceptance:

- pin Docker images in `docker-compose.yml` or document a deployment image policy;
- define staging deployment path;
- verify health checks in staging;
- define backup retention and restore owner;
- assign support owner and escalation path;
- add basic monitoring/logging runbook;
- run pilot onboarding dry run with a named branch owner;
- keep WABA receive-only unless a separate explicit manual-send slice is approved;
- do not claim `PAID_BRANCH_PILOT_READY` until these checks pass.

Status: COMPLETE on 2026-05-23 for deployment-readiness planning and local verification. Docker images are pinned to `postgres:16-bookworm` and `redis:7-alpine`; deployment, monitoring/logging, support/escalation, and paid-pilot gate docs exist; `scripts/deployment_readiness_check.sh` verifies the local friendly-pilot deployment surface. `PAID_BRANCH_PILOT_READY` remains blocked until a real staging deployment, monitoring alerts, named support owners, client onboarding, and billing/data policy evidence exist.

### Slice 11 — Friendly Pilot Demo Packet + UX Smoke

Acceptance:

- client-facing pilot packet exists under `docs/pilot_packet/`;
- one-page pitch, demo walkthrough, friendly-pilot scope, data request, safety summary, pricing options, and feedback form exist;
- `docs/FRIENDLY_PILOT_NEXT_STEPS.md` exists;
- key demo routes are smoke checked locally or browser automation limitation is documented;
- no new core features are added;
- no WABA send, Meta API, live LLM, scraping, secrets, or old UIOS mutation occurs;
- readiness remains `FRIENDLY_PILOT_READY`, not paid-pilot ready.

Status: COMPLETE on 2026-05-23. Route-level UX smoke passed with HTTP 200 for the demo routes. Browser automation was unavailable, so manual browser QA is still required before a real client demo.

### Slice 11.5 — Full Feature Backtest + Browser Demo Rehearsal

Acceptance:

- `docs/FEATURE_BACKTEST_MATRIX.md` lists the demo-critical feature matrix;
- `scripts/run_feature_backtest.sh` runs SaaS health, tests, frontend typecheck/build, pilot readiness, deployment readiness, API feature backtest, safety scans, and browser/route rehearsal;
- `apps/api/app/tests/test_feature_backtest_matrix.py` simulates the full friendly-pilot API workflow with seeded local data only;
- browser route rehearsal exists under `apps/web/e2e/friendly-pilot-demo.spec.ts` with `apps/web/playwright.config.ts`;
- generated reports are written under `results/feature_backtest/`;
- no WABA send endpoint, Meta API, live LLM call, scraping, secrets, old UIOS mutation, or old UIOS runtime dependency is added;
- any P0 demo blocker found by the backtest is fixed narrowly with regression coverage;
- readiness remains capped at `FRIENDLY_PILOT_READY`, never `PAID_BRANCH_PILOT_READY`.

Status: COMPLETE on 2026-05-25. `./scripts/run_feature_backtest.sh` returned `FEATURE_BACKTEST_PASS` with `pass=13 warn=0 fail=0 skipped=0 browser=1`. A P0 demo blocker was found and fixed: the frontend default branch header now points to seeded branch `00000000-0000-0000-0000-000000000011`, so the Agent Action Queue can show demo actions.

### Slice 11.6 — Indonesian Localization For User-Facing SaaS

Acceptance:

- `docs/INDONESIAN_LOCALIZATION_AUDIT.md` exists and covers web demo routes plus pilot packet docs;
- user-facing copy in `apps/web/app/` and `apps/web/components/` is localized for an Indonesian branch audience;
- client-facing pilot packet docs under `docs/pilot_packet/` and `docs/FRIENDLY_PILOT_NEXT_STEPS.md` are localized;
- deterministic WABA draft copy remains natural Indonesian, draft-only, and does not call live LLM;
- `scripts/localization_check.py` exists and writes reports under `results/localization/`;
- `make localization-check` exists;
- technical terms, route paths, enum values, DB/API fields, and developer docs are not treated as localization failures;
- no WABA send endpoint, Meta API, live LLM call, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added;
- current supported readiness remains no higher than `FRIENDLY_PILOT_READY`.

Status: COMPLETE on 2026-06-01 for user-facing Indonesian demo localization. English product/technical terms remain intentionally where they match operator vocabulary or API/system concepts.

### Slice 12 — Commercial SaaS Control Plane Foundation

Acceptance:

- `docs/COMMERCIAL_SAAS_CONTROL_PLANE.md` exists;
- commercial control-plane DB models and Alembic migration exist for subscription plans, subscriptions, agent seat assignments, platform admins, support access events, user sessions, login events, WABA branch configs, lead routing rules, lead assignment events, and agent availability;
- subscription service enforces agent seat limits, released/disabled seats, and suspended subscription blocks;
- session service creates hashed dev sessions, revokes prior sessions under single-active-session policy, writes login events, and supports branch force logout;
- super-admin API foundation requires `X-Platform-Admin-Id` and audits support access with reason;
- branch-admin API foundation exposes subscription, WABA config, routing, sessions, and performance;
- WABA dev ingest can map configured `phone_number_id` to organization/branch and unknown phone IDs fail closed;
- round-robin routing respects active seats and availability;
- performance metrics use `first_agent_action_time` and `first_draft_time` labels, not sent-reply claims;
- frontend pages exist for `/super-admin`, `/super-admin/organizations`, `/super-admin/subscriptions`, `/super-admin/usage`, `/branch-admin`, `/branch-admin/users`, `/branch-admin/subscription`, `/branch-admin/waba`, `/branch-admin/routing`, and `/branch-admin/sessions`;
- no live WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, or old UIOS mutation is added.

Status: COMPLETE on 2026-05-31. This is a foundation for KAIROS multi-tenant commercial operations. It does not implement billing provider integration, production auth/SSO, or paid-pilot SLA operations.

### Slice 12.5 — Commercial Control Plane Backtest + Security Gap Audit

Acceptance:

- `docs/CONTROL_PLANE_BACKTEST_MATRIX.md` exists and covers super-admin, subscriptions/seats, branch admin, sessions, WABA branch config, round-robin routing, performance metrics, frontend control-plane pages, and safety checks;
- `apps/api/app/tests/test_control_plane_backtest_matrix.py` simulates the KAIROS SaaS control flow from platform setup through WABA routing, seat enforcement, sessions, support access, tenant isolation, performance metrics, and route-safety checks;
- focused control-plane test modules pass;
- `scripts/run_control_plane_backtest.sh` runs SaaS health, tests, frontend typecheck/build, pilot readiness, deployment readiness, route safety scan, old-UIOS dependency scan, secret scan, and control-plane UX smoke;
- generated reports are written under `results/control_plane_backtest/`;
- `docs/AUTH_RBAC_PRODUCTION_GAP.md` documents the production auth/RBAC gap that existed before Slice 13;
- `docs/CONTROL_PLANE_UX_SMOKE.md` documents frontend control-plane smoke coverage;
- no WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added;
- current supported verdict remains no higher than `FRIENDLY_PILOT_READY`;
- expected backtest verdict remains no higher than `CONTROL_PLANE_BACKTEST_PASS_WITH_AUTH_LIMITATIONS` until production auth/RBAC is implemented.

Status: COMPLETE on 2026-05-31. `scripts/run_control_plane_backtest.sh` originally passed with `CONTROL_PLANE_BACKTEST_PASS_WITH_AUTH_LIMITATIONS`, `pass=17`, `warn=0`, `fail=0`, `skipped=0`, and Playwright browser smoke enabled. Slice 13 now supersedes the production auth limitation with a local email/password, cookie-session, RBAC, and CSRF foundation. Paid branch pilot remains blocked by staging, monitoring alerts, support owners, DPA/data policy, billing/payment, and auth hardening/security review.

### Slice 13 — Production Auth + RBAC + Session Enforcement

Acceptance:

- choose production auth strategy;
- replace dev-header trust for protected browser/API flows with enforced sessions or equivalent secure tokens;
- implement secure login using passwordless OTP or email/password with secure hashing;
- use HttpOnly cookies or equivalent secure token transport;
- define CSRF policy if cookie-based auth is used;
- enforce session rotation, expiration, revocation, and one-active-session policy in middleware;
- enforce role checks route-by-route for platform admin, HQ/admin, branch manager, and agent;
- enforce branch permissions from authenticated session context;
- harden platform-admin access beyond `X-Platform-Admin-Id`;
- audit login, logout, failed login, force logout, role/permission changes, support access, and session revocation;
- keep WABA receive-only unless a separate explicit live integration slice is approved;
- no send endpoint, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added.

Status: COMPLETE on 2026-05-31. Slice 13 implements email/password login, Argon2id password hashing, HttpOnly cookie sessions, server-side session validation, CSRF enforcement for unsafe cookie-auth requests, single-active-session enforcement, production rejection of dev-header-only protected control-plane access, and focused branch-admin/super-admin RBAC tests. Dev-header auth remains for local/dev/test only. Current readiness remains `FRIENDLY_PILOT_READY`, not paid branch pilot ready.

### Slice 13.5 — Auth Abuse Protection + Password Reset / Invite Flow

Acceptance:

- `docs/AUTH_ABUSE_PROTECTION_AND_RECOVERY.md` exists;
- `auth_rate_limit_events` table exists;
- `user_invites` table exists;
- password reset tokens include purpose/status/request evidence fields;
- failed-login rate limit blocks repeated attempts;
- password reset request rate limit blocks abuse;
- password reset request response avoids user enumeration;
- reset tokens are stored only as hashes;
- reset confirmation changes password and revokes sessions;
- branch-admin invite/list/revoke endpoints exist;
- accept-invite creates or activates user and assigns agent seat when capacity allows;
- raw reset/invite tokens are returned only once in local/friendly-pilot manual-copy mode;
- `scripts/session_cleanup.py` exists and defaults to dry-run;
- frontend exposes forgot-password/manual reset, invite user, invite list, and accept-invite flows;
- no WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added.

Status: COMPLETE on 2026-05-31. Email delivery remains unconfigured, so recovery/invite links are manual-copy pilot mode only. Current readiness remains `FRIENDLY_PILOT_READY`, not paid branch pilot ready.

### Slice 14 — Staging Deployment Drill

Acceptance:

- choose a staging target;
- deploy API/web/worker plus Postgres/Redis or managed equivalents;
- configure staging secrets outside the repo;
- run Alembic migrations in staging;
- run seed only for an explicitly marked staging demo tenant;
- run backup/restore in staging or target managed DB;
- run API/frontend smoke checks against staging URL;
- verify monitoring alert path;
- document rollback evidence;
- keep WABA receive-only unless a separate explicit live integration slice is approved.

Status: PARTIAL on 2026-05-31. The repo now has a staging environment template and a fail-closed staging drill verifier:

- `infra/deploy/staging.env.example`
- `scripts/staging_deployment_drill.py`
- `scripts/staging_deployment_drill.sh`
- `make staging-drill`
- `results/staging_deployment_drill/latest.json`
- `results/staging_deployment_drill/latest.md`
- `docs/STAGING_DEPLOYMENT_DRILL_REPORT.md`

Current drill verdict is expected to remain `STAGING_DRILL_BLOCKED_EXTERNAL_TARGET` until Hans chooses a staging target, configures secrets outside the repo, deploys API/web/worker plus Postgres/Redis or managed equivalents, runs staging migrations/seed/backup/restore, verifies staging API/frontend URLs, and captures monitoring alert evidence. Current supported readiness remains `FRIENDLY_PILOT_READY`; do not mark `PAID_BRANCH_PILOT_READY`.

### Slice 15 — Paid Pilot Gate Evidence Pack

Acceptance:

- DPA/data policy template exists;
- billing/payment operations plan exists;
- MFA/SSO waiver template exists;
- external security review checklist exists;
- paid-pilot support assignment template exists;
- paid-pilot evidence tracker exists;
- fail-closed paid-pilot gate checker exists;
- checker verifies required docs, evidence rows, route safety, secret scan, and old-UIOS runtime dependency scan;
- checker writes reports under `results/paid_pilot_gate/`;
- default mode keeps the gate blocked while evidence is missing;
- `--require-ready` fails closed until all evidence is resolved;
- no WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added.

Status: COMPLETE on 2026-05-31 for repo-local evidence templates and gate checking. Current gate verdict is `PAID_PILOT_GATE_BLOCKED` because real staging evidence, support owners, DPA approval, billing/payment approval, MFA/SSO waiver or implementation, and external security review evidence are still missing.

### Slice 16 — Monitoring Alert Drill Foundation

Acceptance:

- local/external-capable monitoring alert drill script exists;
- Make target exists;
- drill checks monitoring/support docs, route safety, DB health, secret scan, old-UIOS runtime dependency scan, and synthetic alert payload safety;
- drill writes reports under `results/monitoring_alert_drill/`;
- default mode exits zero with local-pass/external-alert-blocked verdict;
- strict mode fails closed until external API URL, web URL, and alert evidence are supplied;
- monitoring docs, support plan, paid-pilot gate, and current status mention the drill and remaining external monitoring blockers;
- no WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added.

Status: PARTIAL on 2026-05-31. Local drill exists and passes with `MONITORING_ALERT_DRILL_LOCAL_PASS_EXTERNAL_ALERT_BLOCKED`. Paid-pilot monitoring remains blocked until strict external alert evidence is supplied.

### Slice 17 — TOTP MFA Foundation

Acceptance:

- `users` table has MFA status/secret/timestamp fields;
- `auth_mfa_recovery_codes` table exists;
- MFA setup starts only from an authenticated cookie session with CSRF;
- setup confirmation verifies a TOTP code before enabling MFA;
- login for an MFA-enabled account returns a short-lived challenge and no session cookie;
- `POST /auth/mfa/verify-login` issues the session only after TOTP or recovery-code verification;
- recovery codes are stored only as hashes and are single-use;
- `/login` handles MFA challenge state without exposing raw session tokens;
- `/account/security` exposes setup/confirm/disable controls and display-once recovery codes;
- focused MFA tests pass;
- paid-pilot gate remains blocked until MFA rollout policy/recovery process, SSO decision/waiver, staging evidence, support/DPA/billing evidence, and external security review are complete;
- no WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added.

Status: COMPLETE on 2026-05-31 for local TOTP MFA foundation. Current supported readiness remains `FRIENDLY_PILOT_READY`; do not mark `PAID_BRANCH_PILOT_READY`.

### Slice 17.5 — MFA Rollout Policy + Recovery Operations Drill

Acceptance:

- `docs/AUTH_MFA_ROLLOUT_POLICY.md` exists;
- `docs/AUTH_MFA_RECOVERY_OPERATIONS_DRILL.md` exists;
- `scripts/mfa_recovery_drill.py` and `scripts/mfa_recovery_drill.sh` exist;
- `make mfa-recovery-drill` runs the local drill;
- drill verifies MFA docs, MFA routes, model markers, migration, focused MFA tests, no-send route safety, old-UIOS dependency scan, and secret scan;
- default verdict is local-pass/policy-blocked until rollout approval, recovery owner, and SSO decision evidence are supplied;
- paid-pilot gate remains blocked without client/staging/security evidence;
- no WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added.

Status: COMPLETE on 2026-05-31 for repo-local MFA rollout/recovery drill foundation. Current supported readiness remains `FRIENDLY_PILOT_READY`; paid-pilot gate remains blocked until external/client-specific evidence is supplied.

### Slice 18 — Auth Email Delivery Readiness Foundation

Acceptance:

- `docs/AUTH_EMAIL_DELIVERY_FOUNDATION.md` exists;
- `auth_email_delivery_events` table exists;
- password reset requests create auditable delivery events;
- branch-admin invites create auditable delivery events;
- delivery events store redacted previews and never store raw reset/invite tokens;
- branch-admin users can review auth email events;
- live email delivery remains disabled/fail-closed until a provider is explicitly configured and tested;
- paid-pilot evidence tracker records the foundation while keeping live email delivery blocked;
- no WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added.

Status: COMPLETE on 2026-05-31 for repo-local auth email delivery event foundation. Current supported readiness remains `FRIENDLY_PILOT_READY`; paid-pilot gate remains blocked until live email delivery evidence or a written waiver is supplied with the rest of the paid-pilot evidence.

### Slice 19 — Docker Build Path Hardening

Acceptance:

- Docker diagnostics are run without pruning images or deleting volumes;
- repo root `.dockerignore` excludes local virtualenvs, `node_modules`, `.next`, results, data, logs, local env files, and other runtime artifacts while preserving source needed by Docker builds;
- API/worker/web Dockerfiles use verified bookworm base-image variants;
- Docker build health script exists and writes reports under `results/docker_build/`;
- `docker compose build --no-cache api worker web` passes;
- Postgres/Redis health remains verified without resetting volumes;
- no WABA send, Meta API, live LLM, scraping, personal WhatsApp QR automation, secrets, old UIOS mutation, or old UIOS runtime dependency is added;
- current readiness remains no higher than `FRIENDLY_PILOT_READY`.

Status: COMPLETE on 2026-06-01. The build context was reduced from hundreds of MB to KB/low-MB scale, API/worker/web builds passed with bookworm variants, and `./scripts/docker_build_health_check.sh` returned `DOCKER_BUILD_PASS`. Paid-pilot gate remains blocked by external/client evidence.

## Roadmap principles

- Build in bounded slices.
- Every slice has acceptance criteria.
- No code slice should secretly change outbound behavior.
- Existing local UIOS runtime remains the base.
- Create docs and dry-run tools before cloud rewrite.
- Enterprise SaaS emerges after pilot proof.

## Phase 0 — Documentation and productization

### Slice 0.1 — Import docs into repo

Create:

```text
docs/productization/property_command_center/*.md
```

Acceptance:

- docs exist;
- no runtime files changed;
- README tells Codex to read UIOS_MEMORY first;
- safety guardrails explicit.

### Slice 0.2 — Branch pilot readiness report design

Draft spec for:

```text
scripts/simulate_branch_pilot_readiness.py
```

No implementation yet unless approved.

## Phase 1 — Local branch-pilot readiness tools

### Slice 1.1 — Dry-run branch pilot readiness CLI

Command:

```bash
python3 scripts/simulate_branch_pilot_readiness.py --json
```

Reads only:

- `data/raw_crm_input.csv`
- `data/listings.csv`
- `data/buyer_requests.csv`
- `data/property_sold_comps.csv`
- `data/waba_message_events.jsonl`
- `data/meta_originated_lead_intake_staging.jsonl`
- dashboard/action artifacts if present

Writes only:

```text
results/productization/branch_pilot_readiness/<timestamp>.json
results/productization/branch_pilot_readiness/latest.json
```

Metrics:

- raw CRM rows;
- listing rows;
- buyer request rows;
- sold comps rows;
- WABA pending review;
- missing next action;
- overdue follow-up;
- data quality blockers;
- import freshness;
- branch pilot readiness verdict.

Acceptance:

- no production data mutation;
- tests use temp fixtures;
- dry-run only;
- report includes no-outbound flags.

### Slice 1.2 — One-branch pilot packet generator

Command:

```bash
python3 scripts/generate_branch_pilot_packet.py --org-name "Demo Agency" --branch-name "Surabaya Timur" --json
```

Output:

- executive summary;
- readiness metrics;
- top blockers;
- proposed pilot scope;
- estimated implementation price;
- recommended first 30 days;
- safety flags.

Writes under:

```text
results/productization/branch_pilot_packet/
```

Acceptance:

- no mutation;
- report is readable by sales/client;
- no guaranteed sales claims.

## Phase 2 — Enterprise schema draft and adapter

### Slice 2.1 — Multi-tenant schema doc and SQL draft

Create:

```text
docs/productization/property_command_center/schema/multi_tenant_schema.sql.md
```

Acceptance:

- SQL is draft/commented;
- maps current CSV files to tables;
- no migrations run.

### Slice 2.2 — CSV-to-SaaS staging preview

Command:

```bash
python3 scripts/preview_saas_staging_import.py --json
```

Purpose:

- preview how local CSV rows would map to SaaS staging tables;
- output counts and conflicts;
- no writes to database.

Acceptance:

- dry-run only;
- no source mutation;
- artifact includes hashes.

## Phase 3 — Branch manager dashboard enhancements

### Slice 3.1 — Manager leakage read model

Build local read model:

```text
results/productization/manager_leakage/latest.json
```

Metrics:

- leads with no next action;
- WABA pending review;
- overdue by agent;
- survey due/today/missed;
- stale leads;
- data enrichment needed;
- top recommended manager actions.

Acceptance:

- read-only;
- no outbound;
- no CRM mutation;
- tests pass.

### Slice 3.2 — Dashboard manager panel

Add a manager panel to existing dashboard or separate view.

Acceptance:

- token/lock behavior preserved;
- no write unless explicit confirmation;
- no WABA send changes;
- mobile safe.

## Phase 4 — Property intelligence graph

### Slice 4.1 — Graph read model

Create read-only graph artifact from current files:

```text
results/property_graph/latest.json
```

Nodes:

- contacts;
- leads;
- listings;
- buyer requests;
- sold comps;
- actions;
- conversations.

Edges:

- contact_has_request;
- request_matches_listing;
- listing_has_sold_comp;
- contact_has_action;
- conversation_mentions_area;
- listing_repost_of;
- action_completed_by.

Acceptance:

- read-only;
- hash lineage;
- no source mutation.

### Slice 4.2 — Graph questions

Add CLI questions:

```bash
python3 scripts/property_graph_query.py --question buyers_for_listing --listing-id LIST-...
python3 scripts/property_graph_query.py --question stale_reposts --area Pakuwon
python3 scripts/property_graph_query.py --question leads_without_stock --area Mulyosari
```

Acceptance:

- deterministic;
- explainable;
- no AI required.

## Phase 5 — WABA enterprise hardening

### Slice 5.1 — WABA policy surface

Add tenant-like policy file for pilot:

```text
config/property_command_center_policy.json
```

Fields:

- manual_send_allowed;
- autonomous_send_allowed=false;
- template_required_outside_window;
- do_not_contact_enforced;
- audit_required;
- allowed_roles;
- branch pilot settings.

Acceptance:

- no behavior change unless explicitly wired;
- docs/test only.

### Slice 5.2 — WABA manual send policy report

Report whether WABA is production-ready:

- token configured;
- phone id configured;
- manual send gate;
- auto-send disabled;
- audit path writable;
- do-not-contact enforcement;
- template handling status.

## Phase 6 — Cloud pilot prototype

Only after local pilot docs/tools are stable.

### Slice 6.1 — FastAPI skeleton

Create isolated `saas_app/` skeleton.

Acceptance:

- no change to existing runtime;
- local server only;
- test endpoint returns version;
- no WABA send.

### Slice 6.2 — PostgreSQL schema and migration

Create migrations for org/branch/user/contact/listing/request.

Acceptance:

- test database only;
- no production local CSV migration;
- unit tests.

### Slice 6.3 — Tenant auth and RBAC

Add auth skeleton.

Acceptance:

- role tests;
- tenant isolation tests.

## Phase 7 — Paid branch pilot

Deliver to a real branch with controlled scope.

Preconditions:

- readiness report;
- data access agreement;
- WABA setup plan;
- import plan;
- training plan;
- support plan;
- rollback plan.

## Codex prompt template

```text
You are Codex inside /Users/hanschristavian/unified-income-os.

Before coding:
1. Read UIOS_MEMORY.md.
2. Read docs/productization/property_command_center/00_CODEX_README_START_HERE.md.
3. Read the slice-specific doc.
4. Run boot/readiness checks.

Task: <slice name>

Hard boundaries:
- no client outbound;
- no autonomous WhatsApp/WABA send;
- no approval queue bypass;
- no production data mutation unless explicitly listed;
- dry-run first;
- backup/audit required for any allowed mutation;
- preserve current tests.

Acceptance:
<insert slice acceptance>
```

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
