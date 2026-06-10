# 09 — Pricing and Go-To-Market Plan for Property Agencies

Date: 2026-05-21

## Pricing strategy

UIOS should not race Closio's low monthly pricing. Closio publicly anchors agency CRM pricing at Rp900k, Rp1.9M, Rp3.2M/month plus AI lead response at Rp8k per qualified lead. UIOS should therefore position itself as **implementation + property intelligence + revenue leakage recovery**, not a cheap CRM subscription.

## Value equation

Property economics:

```text
1 extra closed 1.5B–2B property deal
≈ Rp15M–20M gross commission at ~1%
```

A Rp75M implementation is justified if it helps recover:

```text
4–5 lost deals over the relevant period
```

A Rp350M+ enterprise implementation is justified only when a company has enough branches/leads that leakage is already larger than the software investment.

## Package ladder

### Starter Agent

```text
Setup: Rp5M–10M
Monthly: Rp499k–1.5M
Target: solo agent
```

Includes:

- CRM cleanup;
- basic lead import;
- follow-up reminders;
- listing search;
- buyer search;
- daily action view.

Do not over-customize.

### Solo Pro / Mini Team

```text
Setup: Rp15M–25M
Monthly: Rp1.5M–3M
Target: serious solo agent or 2–3 person team
```

Includes:

- CRM setup;
- listing import;
- buyer request import;
- matching;
- manual WABA workflow;
- survey reminders;
- basic manager view.

### Team Command Center

```text
Setup: Rp35M–75M
Monthly: Rp5M–10M
Target: 3–10 agents
```

Includes:

- branch/team roles;
- lead assignment;
- WABA inbox/manual send;
- listing/request matching;
- follow-up SLA;
- weekly leak report;
- sold-comps basic;
- training.

### Branch Pilot — recommended strategic offer

```text
Implementation: Rp75M
Monthly maintenance: Rp10M–15M
Duration: 45–60 days
Target: 1 branch, 5–15 agents
```

Payment structure:

```text
40% signing
40% after working dashboard/import/WABA staging
20% after UAT + training
```

Minimum 6-month maintenance commitment.

Position this package as an internal sales intelligence and deal recovery layer, not a replacement for the client's public website, property portal presence, or Meta ad account. The branch pilot path is intentionally narrow: one branch proves data cleanup, daily follow-up discipline, WABA review visibility, buyer-listing matching, and manager leakage reporting before regional rollout.

### Regional Rollout

```text
Implementation: Rp150M–300M
Monthly maintenance: Rp20M–50M
Scope: 3–5 branches, 20–50 agents
```

### Enterprise HQ

```text
Implementation: Rp350M–750M+
Monthly maintenance: Rp50M–150M
Contract: annual preferred
```

Pricing model:

```text
base platform fee + branch fee + active-agent fee + analytics/support + pass-through WABA/Meta fees
```

Suggested:

```text
Base: Rp25M–50M/month
Branch: Rp2.5M–5M/branch/month
Active agent: Rp150k–350k/agent/month
Premium analytics: Rp10M–25M/month
Implementation: quoted separately
```

## When to quote 100M+

Quote 100M+ only if the prospect has at least three of these:

- 5+ agents;
- 300+ leads/month;
- multiple lead sources;
- WABA/Instagram/Facebook inbound pain;
- 20M+/month ad spend;
- missing follow-up visibility;
- no branch manager dashboard;
- no listing/request matching process;
- survey pipeline is not tracked;
- owner/manager believes deals are leaking.

Do not quote 100M to small solo agents unless they explicitly ask for done-for-you custom implementation and understand the ROI.

## Sales positioning

### Bad pitch

> “We are a CRM with AI.”

### Better pitch

> “We are a property sales recovery system. We show which leads are leaking, which buyers match which listings, which properties are under-market compared to sold evidence, and what each agent must do today.”

### Enterprise pitch

> “You already have agents, leads, listings, and ad spend. UIOS connects them into one decision layer so managers can see leakage and agents get daily next actions.”

## Pilot success promise

Do not promise more deals.

Promise measurable operational outcomes:

- lower pending WABA review backlog;
- more leads with next action;
- fewer overdue follow-ups;
- clearer survey queue;
- searchable listing/request data;
- explainable match workflow;
- branch manager visibility.

## Pilot success metrics

Within 60 days:

- 90%+ of new leads staged/captured;
- 90%+ of qualified leads have next action;
- overdue follow-up count reduced by 50%;
- WABA pending review reduced and visible daily;
- agents use match workflow weekly;
- manager reviews leakage report weekly;
- no unauthorized outbound sends.

## Sales discovery questions

Ask:

1. How many agents are in the branch?
2. How many leads per month?
3. Where do leads enter: WhatsApp, IG, FB, website, portals?
4. How are leads assigned today?
5. How many leads have no follow-up after first reply?
6. How do agents find matching listings?
7. How do you know a listing is priced well?
8. How do you track survey booked/done/follow-up?
9. How do managers check agent performance?
10. How much ad spend is wasted due to no follow-up?

## Offer structures

### Safer first-client offer

```text
Rp50M setup
Rp7.5M/month
+ optional Rp3M–5M per verified recovered closing
```

Use for smaller agency.

### Recommended branch offer

```text
Rp75M implementation
Rp10M–15M/month
45–60 days
```

Use for serious branch pilot.

### Premium branch offer

```text
Rp100M implementation
Rp15M–25M/month
```

Use if the client wants WABA, imports, manager dashboard, matching, and training.

### Enterprise offer

```text
Rp350M–750M implementation
Rp50M–150M/month
Annual contract
```

Use only after pilot evidence.

## Implementation scope included in 75M pilot

- branch audit;
- data cleanup plan;
- agent list setup;
- lead import;
- WABA staging/manual inbox;
- listing import/backfill;
- buyer request import/backfill;
- search and match workflow;
- follow-up/survey queues;
- manager dashboard;
- weekly leak report;
- training;
- 30-day support.

## What is not included by default

- guaranteed sales;
- full website replacement;
- native iOS/Android apps;
- custom portal integration;
- e-signature;
- payroll/commission automation;
- autonomous AI lead response;
- unlimited import cleanup;
- unlimited custom reports.

## Competitive pricing note

Because Closio anchors low monthly pricing, UIOS must charge setup for implementation, data migration, intelligence, and workflow change. The monthly fee supports maintenance, WABA support, reports, reliability, and continuous improvement.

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
