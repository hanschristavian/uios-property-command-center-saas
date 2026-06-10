# 00 — Codex README: Start Here

Date: 2026-05-21
Repo: `/Users/hanschristavian/unified-income-os`
Target: UIOS Property Command Center — Agency / Developer SaaS Edition

## SaaS repo addendum

This normalized copy lives in the new greenfield repo:

`/Users/hanschristavian/uios-property-command-center-saas`

The original local UIOS runtime remains reference-only. For this SaaS repo, inspect with:

```bash
cd /Users/hanschristavian/uios-property-command-center-saas
make boot-check
make test
```

Do not run, restart, repair, or mutate services in `/Users/hanschristavian/unified-income-os` while working in this SaaS repo. The reference repo is used for memory, safety law, deterministic property patterns, and product context only.

Local development quickstart:

```bash
cp .env.example .env
make boot-check
make seed-demo
make dev
```

`make dev` requires Docker. Missing Docker, FastAPI, SQLAlchemy, Alembic, or pytest should be reported as local dependency status, not worked around with live UIOS restarts.

## Mandatory instruction for Codex

Codex must start by reading:

```bash
cat /Users/hanschristavian/unified-income-os/UIOS_MEMORY.md
```

Then inspect the current repo structure before changing anything:

```bash
cd /Users/hanschristavian/unified-income-os
find . -maxdepth 2 -type f | sort | sed 's#^./##' | head -200
python3 scripts/boot_check.py
python3 scripts/runtime_health_check.py --strict
python3 scripts/telegram_readiness_check.py
```

If any check fails, Codex must record the failure and avoid invasive code changes until the failure is understood.

## Productization instruction

This bundle is a **design and implementation guide**. It does not mean Codex should immediately rebuild the system into full SaaS. First build bounded, testable slices that preserve the current operator system.

Recommended first path:

1. Create docs in-repo under `docs/productization/property_command_center/`.
2. Add no runtime mutation.
3. Add no cloud deployment yet.
4. Add no autonomous sending.
5. Add no WhatsApp scraping.
6. Build the enterprise data model and migration notes first.
7. Build a dry-run pilot package for one branch before multi-tenant SaaS.

## Repo assumptions from current UIOS memory

The current UIOS system is local-first, file-backed, and safety-gated. It has:

- `UIOS_MEMORY.md`
- `config/uios_loop_policy.json`
- `config/uios_status.json`
- `config/approval_queue.json`
- `data/raw_crm_input.csv`
- `data/listings.csv`
- `data/buyer_requests.csv`
- `data/property_sold_comps.csv`
- `data/waba_message_events.jsonl`
- `data/meta_originated_lead_intake_staging.jsonl`
- `results/dashboard/property_command_center.json`
- Telegram and dashboard operator surfaces
- manual WABA inbox and audited manual sends
- property listing/request import from supervised chat exports
- sold-comps and deal-radar logic
- Meta Ads quality report logic
- mobile dashboard / command center

## Implementation philosophy

Codex must follow the UIOS pattern:

- deterministic first;
- dry-run first;
- preview before apply;
- backup before mutation;
- audit after mutation;
- no direct client outbound;
- explicit no-outbound flags in every artifact;
- tests before and after each slice;
- preserve live route config and operator data.

## Forbidden changes unless explicitly approved by Hans

- Do not delete or rewrite `data/listings.csv`.
- Do not delete or rewrite `data/buyer_requests.csv`.
- Do not delete or rewrite `data/raw_crm_input.csv` except through existing backup/audit-safe paths.
- Do not bypass `config/approval_queue.json`.
- Do not create a WhatsApp auto-reply daemon.
- Do not use unofficial/private WhatsApp APIs.
- Do not scrape WhatsApp Web.
- Do not use browser automation to send messages.
- Do not make Meta Ads budget/campaign mutations.
- Do not claim guaranteed market valuation or guaranteed closing.
- Do not mix affiliate/insurance/trading/luggage into the company SaaS edition.

## The first three Codex tasks

### Task A — Documentation import only

Create:

```text
docs/productization/property_command_center/
  INDEX.md
  masterplan.md
  prd.md
  architecture.md
  infrastructure.md
  data_model.md
  integrations_waba.md
  competitor_analysis.md
  pricing_gtm.md
  security_privacy.md
  implementation_roadmap.md
  testing_acceptance.md
  operations_runbook.md
  ui_ux_spec.md
  ai_copilot_guardrails.md
```

Acceptance:

- files exist;
- no runtime files changed;
- no tests required beyond read-only checks;
- docs explicitly preserve UIOS safety law.

### Task B — Enterprise schema design, no runtime migration

Add docs and optionally SQL draft under:

```text
docs/productization/property_command_center/schema/
  multi_tenant_schema.sql.md
```

Acceptance:

- schema is draft-only;
- existing CSV runtime remains unchanged;
- migration plan maps current CSV tables to SaaS tables.

### Task C — Branch pilot simulator, dry-run only

Build a simulator that reads existing local CSVs and produces a branch-pilot report without mutating data:

```bash
python3 scripts/simulate_branch_pilot_readiness.py --json
```

It should report:

- CRM rows count;
- listing rows count;
- buyer request rows count;
- sold comps count;
- WABA pending review count;
- missing next_action_at count;
- import freshness;
- major blockers;
- branch-pilot readiness verdict.

Acceptance:

- report writes under `results/productization/branch_pilot_readiness/`;
- no production data mutation;
- tests use temp fixtures.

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
