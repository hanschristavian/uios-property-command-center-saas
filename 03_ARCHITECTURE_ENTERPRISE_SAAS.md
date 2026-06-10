# 03 — Architecture: Enterprise SaaS Edition

Date: 2026-05-21

## Architecture stance

UIOS Property Command Center should evolve from local-first CSV/runtime into a multi-tenant SaaS while preserving the UIOS control-plane discipline:

- explicit state;
- approval boundaries;
- audit trails;
- local lineage where useful;
- deterministic parsing before LLM;
- bounded loops;
- safe failure behavior.

## High-level architecture

```text
Client channels
  ├─ WhatsApp Business Platform / WABA
  ├─ Instagram DM / comments
  ├─ Facebook Lead Ads / Click-to-WA Ads
  ├─ Website lead forms
  ├─ Property portals / CSV import
  ├─ Supervised WhatsApp/Telegram export backfill
  └─ Manual Add Lead

API Gateway / Web App
  ├─ Auth + RBAC
  ├─ Tenant context resolver
  ├─ Dashboard API
  ├─ WABA webhook API
  ├─ Import API
  ├─ Matching API
  ├─ Action API
  └─ Admin API

Core services
  ├─ Lead Intake Service
  ├─ CRM Service
  ├─ Listing Service
  ├─ Buyer Request Service
  ├─ Match Service
  ├─ Action / Follow-Up Service
  ├─ Survey Service
  ├─ Sold-Comps Service
  ├─ Deal Radar Service
  ├─ Meta Ads Quality Service
  ├─ Notification Service
  ├─ AI Copilot Service
  └─ Audit / Control Plane Service

Data layer
  ├─ PostgreSQL primary database
  ├─ Redis cache / queues
  ├─ Object storage for media/import artifacts
  ├─ Search index / vector index
  ├─ Analytics warehouse or read models
  └─ Append-only audit/event log

Ops layer
  ├─ Observability
  ├─ Backup/restore
  ├─ Secrets manager
  ├─ CI/CD
  ├─ Tenant migration jobs
  └─ Support/admin console
```

## Deployment patterns

### Pattern A — Local-first pilot

Use existing local UIOS runtime for one paid pilot.

Pros:

- fast;
- low infra cost;
- uses working code;
- excellent for proof.

Cons:

- not true SaaS;
- hard for branch/HQ roles;
- limited uptime/security story.

### Pattern B — Private cloud per client

One cloud deployment per agency.

Pros:

- easier tenant isolation;
- enterprise trust;
- simpler custom implementation;
- no shared noisy-neighbor risk.

Cons:

- higher ops cost;
- slower scaling;
- more manual maintenance.

### Pattern C — True multi-tenant SaaS

Shared platform with tenant isolation.

Pros:

- scalable;
- recurring revenue;
- productized onboarding;
- easier updates.

Cons:

- requires serious architecture;
- security/RBAC hard;
- migrations and support complexity.

Recommended path:

```text
Pilot: Pattern A/B hybrid
First agency: Pattern B private cloud
SaaS scale: Pattern C after 2–3 paid pilots
```

## Tenancy model

### Required tenant keys

Every business object must include:

- `org_id`
- `branch_id` where applicable
- `created_by_user_id`
- `source_channel`
- `source_artifact_id`
- `data_version`
- `created_at`
- `updated_at`

### Tenant isolation rule

All queries must enforce `org_id`. Branch-level users must also enforce branch visibility unless explicitly authorized.

### Role model

| Role | Scope | Permissions |
|---|---|---|
| Super Admin | platform | support-only, no client messages |
| Org Owner | org | full org config, billing, data export |
| HQ Admin | org | branches, users, analytics |
| Branch Manager | branch | assign leads, view agents, reports |
| Agent | own/team | manage assigned leads, search/match |
| Admin/VA | branch | import, clean data, schedule actions |
| Analyst | org/branch | read-only reports |

## Control plane architecture

Existing UIOS files map to SaaS concepts:

| Local UIOS | SaaS equivalent |
|---|---|
| `UIOS_MEMORY.md` | tenant/system operating memory + implementation notes |
| `uios_loop_policy.json` | tenant policy table + feature flags |
| `uios_status.json` | tenant status table + dashboard health API |
| `approval_queue.json` | approval queue table |
| `data/*csv` | PostgreSQL tables + import artifacts |
| `results/*` | object storage + audit/report tables |
| dashboard token | auth session + RBAC + action confirmation |

## Service details

### Lead Intake Service

Responsibilities:

- receive inbound source event;
- normalize identity;
- extract lead facts;
- create staging record;
- run dedupe;
- assign to agent/branch;
- set next action;
- notify owner/agent/manager.

Inputs:

- WABA webhook events;
- Instagram events;
- Facebook lead data;
- CSV imports;
- website forms;
- manual form.

Outputs:

- `lead_staging`;
- `contact`;
- `lead_assignment`;
- `interaction_log`;
- `action_queue`.

### Listing Service

Responsibilities:

- store active listings;
- preserve source evidence;
- parse price/spec/area;
- detect repost/duplicate;
- handle status transitions;
- provide search API.

### Buyer Request Service

Responsibilities:

- store buyer/renter requests;
- parse requirements;
- link to contacts;
- expose request search;
- prepare match jobs.

### Match Service

Responsibilities:

- score listings against requests;
- explain match reasons;
- separate owned stock vs market fallback;
- build recommendation bundles;
- write match events.

### Sold-Comps Service

Responsibilities:

- store sold evidence;
- compare active listings with comps;
- generate confidence-labeled verdicts;
- support manager/deal-radar view;
- never mutate active listing search by default except sold suppression references.

### Action Service

Responsibilities:

- manage follow-up, survey, note, status, done, snooze, nurture;
- enforce action-state ledger;
- prevent stale repeated actions;
- produce agent/manager queue.

### AI Copilot Service

Responsibilities:

- draft responses;
- summarize conversation;
- extract facts;
- suggest next steps;
- produce manager coaching notes;
- never send directly.

## Event model

Use append-only domain events:

```text
lead.staged
lead.committed
lead.assigned
conversation.received
reply.drafted
reply.sent.manual
listing.imported
listing.deduped
buyer_request.imported
match.generated
survey.scheduled
survey.completed
action.created
action.completed
sold_comp.added
deal_radar.generated
policy.changed
approval.requested
approval.resolved
```

## Read models

Create read models for speed:

- `agent_today_view`
- `branch_manager_dashboard`
- `hq_dashboard`
- `listing_search_index`
- `buyer_request_search_index`
- `match_explanation_view`
- `deal_radar_view`
- `ads_quality_view`
- `data_quality_view`

## AI architecture

AI is an overlay, not core truth.

```text
structured data + deterministic parser + policy + retrieved context
  → prompt builder
  → model call
  → safety filter
  → review-only output
  → approval/action queue
```

AI outputs must include:

- model;
- prompt version;
- context ids;
- confidence;
- blocked flags;
- human-review required flag.

## Migration from local UIOS

### Step 1 — Keep local CSV as source of truth

Build read-only reports on top of current files.

### Step 2 — Create SaaS schema draft

Map each CSV column to SaaS tables.

### Step 3 — Add import adapter

Convert CSV rows into SaaS staging tables, not production tables.

### Step 4 — Validate with preview

Compare counts, hashes, and sample rows.

### Step 5 — Enable pilot org

Create one org/branch with migrated/staged data.

### Step 6 — Disable risky features

Autonomous AI reply remains disabled.

## Architecture anti-patterns

- one giant “CRM row” table;
- AI-first parser without deterministic fallback;
- send-message path inside webhook handler;
- no tenant id on data;
- no source evidence;
- mixing sold comps into active listings;
- allowing branch users to see all org data by accident;
- using WABA export/backfill as primary enterprise intake;
- relying only on Telegram bot for enterprise workflows.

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
