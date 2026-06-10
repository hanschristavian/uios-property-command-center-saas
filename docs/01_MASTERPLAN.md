# 01 — Masterplan: UIOS Property Command Center SaaS

Date: 2026-05-21

## Executive thesis

UIOS should become a **Property Sales Command Center** for Indonesian real estate agencies and developer sales teams. It should not become a generic CRM, generic chatbot, or simple WhatsApp inbox.

The winning category is:

> **Internal property sales intelligence layer for branches, agents, leads, listings, buyer requests, follow-up, survey, sold-comps, and manager control.**

This product is built from the existing UIOS CRM PROPERTY base model and keeps the same operating law: local-first lineage, human-approved outbound, deterministic property parsing, auditability, and decision-center behavior.

## Why this exists

Indonesian property agencies lose money not only because leads are bad, but because:

- WhatsApp leads live on personal phones;
- broker group listings are noisy and duplicated;
- buyer requests are not matched quickly to stock;
- survey follow-ups rely on agent memory;
- managers cannot see where leads die;
- ad spend decisions are made from CPL instead of survey/close evidence;
- sold evidence is not connected to active listing decisions;
- AI chatbots can reply but do not understand property sales operations deeply.

UIOS already solves many of these internally. The SaaS edition packages that intelligence for teams.

## Closio implications

Closio Estate has validated the market category. Their public positioning is very close to the desired category: operating system for real estate agencies, lead capture from WhatsApp/Instagram/Facebook/website, property database, smart matching, AI responses, automated follow-ups, dashboards, website sync, mobile apps, and agency pricing.

This means UIOS cannot win by saying “we have CRM + AI.” Closio already says that.

UIOS must win by saying:

> “We have the property intelligence layer your generic CRM does not: broker-group ingestion, duplicate/repost cleanup, buyer-request extraction, sold-comps value evidence, under-market radar, area price-band momentum, and conservative human-safe WABA workflows.”

## Product name options

Recommended external names:

1. **UIOS Property Command Center** — strongest continuation of UIOS.
2. **PropOS Indonesia** — simpler market-facing name.
3. **BrokerGraph** — highlights listing/request/sold-comps graph.
4. **DealRadar Property OS** — highlights under-market and lead leakage discovery.

Recommended for now:

> **UIOS Property Command Center**

## Market segments

### Segment A — Solo agent

Use only for early revenue and validation.

- Setup: Rp5M–25M
- Monthly: Rp499k–3M
- Main value: CRM cleanup, lead actions, follow-up reminders, listing search, buyer matching.
- Risk: hard to sell high implementation price.

### Segment B — Small team / mini agency

Best early target.

- 3–10 agents
- 200–1,000 leads/month
- often uses WhatsApp, spreadsheets, and ad hoc group listings
- Setup: Rp25M–75M
- Monthly: Rp5M–15M

### Segment C — Branch pilot for large agency

Best strategic wedge.

- One branch of Xavier Marks / Brighton-like agency
- 5–20 agents
- 1 WABA path or supervised import flow
- Setup: Rp75M–150M
- Monthly: Rp10M–25M

### Segment D — Regional / enterprise rollout

Only after pilot evidence.

- 3–10 branches
- 20–150 agents
- dedicated onboarding and support
- Setup: Rp150M–750M+
- Monthly: Rp30M–150M+

## Strategic moat

### Moat 1 — Property intelligence graph

Represent relationships between:

```text
Organization → Branch → Agent → Lead → Conversation → Buyer Request → Listing → Survey → Offer → Sold Comp → Commission → Area Momentum
```

Generic CRMs track contacts. UIOS should track **property-deal relationships**.

### Moat 2 — Broker-group intelligence

Property agencies operate in messy chat ecosystems. UIOS should parse, dedupe, and summarize:

- new listings;
- request posts;
- sold evidence;
- price drops;
- duplicate/reposted listings;
- suspicious under-market listings;
- agent/owner contact evidence;
- raw source lineage.

### Moat 3 — Sold-comps + deal radar

UIOS already has a sold-comps support direction. SaaS must elevate it into manager-facing evidence:

- active listing vs sold comps;
- under-market strong/weak;
- fair;
- overpriced;
- insufficient evidence;
- exclusions and confidence labels.

### Moat 4 — Human-safe AI

In real estate, an uncontrolled bot can damage a high-value sale. UIOS should be more conservative than generic AI-auto-reply competitors:

- AI drafts;
- AI classifies;
- AI recommends;
- humans approve;
- every suggestion has evidence;
- all actual sends are auditable.

### Moat 5 — Manager leak dashboard

A branch owner wants to know:

- which agents are late;
- which leads have no next action;
- which listings have buyer demand;
- which buyer requests have no stock;
- which WABA conversations are pending;
- which ad sources generate surveys, not just cheap leads;
- which deals are stalled after survey.

## North-star metric

The north-star metric should not be “messages sent.”

Use:

> **Qualified lead with next action rate**

Definition:

```text
qualified_leads_with_next_action / qualified_leads
```

Supporting metrics:

- first-response SLA compliance;
- overdue follow-up count;
- survey booking rate;
- survey completion rate;
- buyer-listing match coverage;
- WABA pending review backlog;
- stale lead reactivation count;
- matched listing recommendations sent;
- branch leakage score.

## Product editions

### Edition 1 — Operator Edition

Internal Hans/private local system.

Do not sell broadly.

### Edition 2 — Agent Pro

For solo/mini-team.

- CRM
- listing search
- buyer request search
- match
- WABA inbox/manual send
- daily action board
- sold comps basic

### Edition 3 — Branch Command Center

Primary commercial product.

- multi-agent branch dashboard;
- lead assignment;
- WABA lead staging;
- listing/request import;
- buyer-listing matching;
- survey/follow-up queues;
- manager compliance board;
- weekly leak report.

### Edition 4 — Enterprise HQ

- branch hierarchy;
- HQ analytics;
- WABA numbers per branch;
- role-based access;
- advanced audit;
- API integrations;
- custom onboarding;
- annual contract.

## Rollout model

### Phase 0 — Productization docs

Deliver this documentation bundle into the repo.

### Phase 1 — Branch pilot simulator

Build a dry-run simulator that evaluates whether a client/branch is ready.

### Phase 2 — One-branch implementation

Use existing local UIOS patterns but add org/branch/agent abstraction in docs and reports.

### Phase 3 — Multi-user cloud pilot

Move from CSV-local runtime to PostgreSQL-backed tenant model while preserving audit rules.

### Phase 4 — Multi-branch SaaS

Introduce org, branch, agent roles, WABA per branch, billing, admin console, monitoring.

### Phase 5 — Enterprise platform

SSO, advanced security, API exports, data warehouse, SLA, enterprise support.

## Enterprise pricing direction

### Branch pilot

```text
Implementation: Rp75M–150M
Maintenance: Rp10M–25M/month
Duration: 45–60 days
Scope: 1 branch, 5–20 agents
```

### Regional rollout

```text
Implementation: Rp150M–300M
Maintenance: Rp20M–50M/month
Scope: 3–5 branches, 20–50 agents
```

### Enterprise HQ

```text
Implementation: Rp350M–750M+
Maintenance: Rp50M–150M/month
Contract: annual preferred
```

### Pricing equation

```text
monthly = platform_base + branch_count * branch_fee + active_agent_count * user_fee + premium_analytics + support_tier + pass_through_fees
```

Recommended:

```text
platform_base = Rp25M–50M/month
branch_fee = Rp2.5M–5M/branch/month
user_fee = Rp150k–350k/active agent/month
premium_analytics = Rp10M–25M/month
WABA/Meta/message fees = pass-through
```

## What not to do

- Do not fight Closio on generic CRM alone.
- Do not fight respond.io or SleekFlow on generic omnichannel inbox.
- Do not fight Cekat only on AI-agent automation.
- Do not sell broad UIOS income streams to agencies.
- Do not promise guaranteed closes.
- Do not launch with autonomous AI reply as the hero feature.

## Strategic recommendation

The first monetizable move should be:

> **Paid branch pilot: Rp75M implementation + Rp10M–15M/month maintenance.**

This is more credible than immediately selling full enterprise, and more valuable than a small 5M setup. It lets UIOS prove operational leakage reduction while building toward enterprise SaaS.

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

## External Reference Snapshot

Observed on 2026-05-21.

- Closio Estate home: https://closioestate.com/en/
- Closio Estate features: https://closioestate.com/en/features/
- Closio Estate pricing: https://closioestate.com/en/pricing/
- respond.io pricing: https://respond.io/pricing
- SleekFlow pricing: https://sleekflow.io/pricing
- Cekat AI home: https://cekat.ai/

Use these as market references, not as source code requirements. Competitor facts can change; when building sales collateral, re-check before publishing.
