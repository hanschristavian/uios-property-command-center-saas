# 04 — Infrastructure and Deployment Plan

Date: 2026-05-21

## Infrastructure goals

The enterprise SaaS infrastructure must support:

- multi-tenant web app;
- official WABA/Meta integrations;
- import/backfill pipelines;
- property search and matching;
- sold-comps/deal radar;
- dashboards for agents/managers/HQ;
- auditability and rollback;
- low operational risk;
- safe deployment progression from local pilot to enterprise.

## Recommended architecture phases

### Phase 1 — Local/private pilot

Use current local UIOS and add reports/docs only.

Infrastructure:

- Mac/local machine or small VPS;
- local dashboard;
- local files;
- supervised import;
- WABA staging if configured;
- no multi-tenant live customer platform.

Use this for:

- demo;
- personal proof;
- one paid controlled pilot.

### Phase 2 — Private cloud single-client

Use a dedicated cloud deployment for one agency.

Recommended stack:

```text
Frontend: Next.js / React or existing HTML dashboard hardened
Backend: FastAPI or Django/FastAPI hybrid
Database: PostgreSQL
Queue: Redis + RQ/Celery/Arq
Object storage: S3-compatible
Search: Postgres full-text first, then Meilisearch/OpenSearch if needed
Vector: pgvector or separate vector DB later
Hosting: Railway/Fly.io/Render/Hetzner/AWS Lightsail initially, AWS/GCP later
Secrets: cloud secrets manager or Doppler/1Password environment injection
Monitoring: Sentry + UptimeRobot/BetterStack + structured logs
```

### Phase 3 — Multi-tenant SaaS

Scale to shared platform.

Add:

- tenant-aware auth;
- org/branch/user roles;
- billing;
- admin console;
- WABA setup wizard;
- data import UI;
- queue workers;
- scheduled jobs;
- migrations;
- per-tenant feature flags;
- support impersonation with strict audit.

## Environment design

### Local development

```text
ENV=local
DATABASE_URL=postgresql://localhost/uios_dev
REDIS_URL=redis://localhost:6379/0
WABA_SEND_ENABLED=false
AI_AUTOSEND_ENABLED=false
```

### Staging

```text
ENV=staging
TENANT_MODE=multi_tenant_test
WABA_WEBHOOK_VERIFY=true
WABA_SEND_ENABLED=false by default
REAL_CLIENT_SENDS=false
```

### Production

```text
ENV=production
TENANT_MODE=multi_tenant
WABA_SEND_ENABLED=policy_gated
AI_AUTOSEND_ENABLED=false
AUDIT_REQUIRED=true
BACKUP_REQUIRED=true
```

## Network architecture

```text
Internet
  → CDN/WAF
  → Web app/API load balancer
  → app containers
  → queue workers
  → PostgreSQL private network
  → Redis private network
  → object storage
  → observability tools
```

Webhook paths:

```text
Meta/WABA → /webhooks/waba/:tenant_slug or /webhooks/waba
Instagram → /webhooks/instagram
Facebook lead → /webhooks/meta-lead
```

Webhook handlers must:

1. verify signature;
2. resolve tenant by phone number id/page id/app config;
3. persist event;
4. stage lead/conversation;
5. enqueue processing;
6. never auto-send from webhook request handler.

## Database infrastructure

### Minimum production database

- PostgreSQL 15+
- daily backups;
- PITR where available;
- encrypted at rest;
- row-level tenant constraints in app logic and optionally RLS;
- migration tool: Alembic/Django migrations/Prisma migrations.

### Initial database sizing

For a branch pilot:

- 1–20 agents;
- 5k–100k contacts;
- 10k–1M listing rows if importing broker data;
- 5k–100k buyer requests;
- 1M+ message events possible over time.

Use indexes early:

- `(org_id, branch_id)`;
- `(org_id, phone_hash)`;
- `(org_id, canonical_area)`;
- `(org_id, price_idr)`;
- `(org_id, listing_status)`;
- `(org_id, next_action_at)`;
- `(org_id, assigned_agent_id)`;
- `(org_id, created_at)`;
- full-text index on normalized listing/request text.

## Queue jobs

Use background workers for:

- import parsing;
- listing compaction;
- buyer-request extraction;
- match generation;
- sold-comps comparison;
- deal radar generation;
- Meta Ads report generation;
- AI draft generation;
- dashboard read model refresh;
- daily/weekly reports.

Queue policy:

- idempotency key required;
- retry limit required;
- failure artifact required;
- no send-message job unless created by explicit manual-send action.

## Object storage

Store:

- import source files;
- normalized chat exports;
- media attachments if needed;
- report artifacts;
- audit snapshots;
- generated PDFs;
- backup bundles.

Never store raw secrets or tokens in artifacts.

## Observability

Minimum:

- request logs;
- error tracking;
- WABA webhook health;
- queue length;
- stuck jobs;
- failed import count;
- slow search queries;
- database size;
- tenant storage use;
- pending WABA review count;
- no-next-action count;
- dashboard freshness.

Critical alerts:

- WABA webhook failing;
- send endpoint error spike;
- database backup failed;
- queue blocked > 15 minutes;
- search latency > threshold;
- data import failed;
- tenant policy violation;
- audit write failed.

## Backup and restore

### Backups

- database daily backup;
- PITR if possible;
- object storage versioning;
- tenant export snapshots;
- pre-migration backups;
- pre-import snapshots for destructive maintenance.

### Restore levels

1. Single object/report restore.
2. Single tenant table restore.
3. Whole tenant restore.
4. Whole platform restore.

Every restore must:

- require admin role;
- require confirmation;
- produce preview;
- write audit;
- preserve before/after snapshots.

## CI/CD

Minimum pipeline:

```text
lint
unit tests
integration tests
migration dry-run
security scan
build artifact
deploy staging
staging smoke tests
manual production approval
production deploy
post-deploy smoke tests
```

No auto-prod deploy for WABA/send behavior changes.

## Deployment gates

### P0 gate

Cannot deploy if:

- send safety tests fail;
- tenant isolation tests fail;
- WABA signature tests fail;
- audit logging tests fail;
- migrations fail;
- no rollback path.

### P1 gate

Warn/block depending on environment:

- dashboard freshness regression;
- slow search regression;
- import parser quality drop;
- missing docs for changed workflow.

## Cost model

### Pilot infra cost

Small private cloud:

- VPS/app: Rp300k–1.5M/month;
- database: Rp500k–3M/month;
- object storage: low initially;
- monitoring: Rp0–1M/month;
- WABA fees: pass-through.

### Enterprise infra cost

- app containers;
- managed PostgreSQL;
- workers;
- Redis;
- storage;
- observability;
- support/admin tooling;
- WABA and Meta pass-through.

Price must include support and implementation, not only infra.

## Infrastructure risks

1. CSV-era logic can become slow at SaaS scale.
2. Search needs indexing before large enterprise rollout.
3. WABA webhook and send policy must be separated.
4. Tenant isolation must be designed before customer data enters the platform.
5. Import artifacts can become huge; storage lifecycle rules are needed.
6. AI drafts can increase cost if uncontrolled; use quotas and caching.
7. Enterprise security expectations exceed local prototype standards.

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
