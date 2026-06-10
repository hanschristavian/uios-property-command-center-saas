# 10 — Implementation Roadmap and Codex Slices

Date: 2026-05-21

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
