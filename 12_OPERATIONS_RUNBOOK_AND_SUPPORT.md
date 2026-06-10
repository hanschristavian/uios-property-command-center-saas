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
