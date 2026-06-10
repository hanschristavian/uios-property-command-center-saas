# 02 — Product Requirements Document: UIOS Property Command Center

Date: 2026-05-21

## Product overview

### Product name

UIOS Property Command Center

### One-line description

A property-specific sales command center for Indonesian real estate teams that captures leads, manages listings and buyer requests, matches buyers to stock, tracks follow-ups and surveys, surfaces sold-comps evidence, and gives agents/managers daily next actions without hidden autonomous client outbound.

### Product type

Vertical SaaS / hybrid implementation platform for property agencies and developer sales teams.

### Non-goal

This is not a generic CRM, not a WhatsApp blast tool, not a property portal replacement, not an autonomous sales bot, and not a valuation guarantee engine.

## Personas

### Persona 1 — Agent

Needs:

- know who to reply to today;
- see lead summary quickly;
- find matching listings fast;
- send curated recommendations;
- schedule survey reminders;
- see buyer/request history;
- avoid forgetting follow-ups.

Pain:

- too many WhatsApp chats;
- listings scattered across groups;
- buyer requests buried in chats;
- unsure which listing is still relevant;
- manual follow-up burden.

### Persona 2 — Branch manager

Needs:

- know which leads are stuck;
- know which agents are slow;
- know WABA pending review backlog;
- know survey pipeline;
- know listing/request demand imbalance;
- know ad source quality;
- coach agents.

### Persona 3 — HQ / owner

Needs:

- branch leaderboard;
- source ROI;
- revenue leakage reports;
- compliance and audit;
- data quality visibility;
- high-level pipeline health.

### Persona 4 — Admin / VA

Needs:

- import leads;
- clean CRM;
- update listing status;
- stage buyer requests;
- review duplicates;
- generate reports;
- never accidentally message a client.

## Jobs to be done

1. When a lead enters through WABA/Instagram/Facebook/website/import, create a staged lead with source evidence and assign it safely.
2. When an agent opens the dashboard, show who needs action today.
3. When a buyer asks for a property, match them to relevant listings and explain why.
4. When a listing enters the system, identify potential matching buyers and under-market signals.
5. When a survey is booked or done, ensure follow-up does not depend on memory.
6. When a manager checks branch performance, show leakage and next fix.
7. When sold evidence arrives, make it usable for decision support without contaminating active search.
8. When AI drafts a reply, keep it bounded, reviewable, and evidence-based.

## Functional modules

### Module A — Organization and roles

Requirements:

- support organization, branch, team, user, role;
- roles: owner, HQ admin, branch manager, agent, admin/VA, read-only analyst;
- every lead/listing/request belongs to org and optionally branch;
- every action has actor and source.

P0 requirements:

| ID | Requirement |
|---|---|
| ORG-01 | Create org profile with name, domain, plan, timezone, locale |
| ORG-02 | Create branch records with location, manager, WABA config |
| ORG-03 | Invite users and assign roles |
| ORG-04 | Enforce row-level tenant isolation |
| ORG-05 | Write audit log for role changes |

### Module B — Lead intake and staging

Sources:

- WABA inbound webhook;
- Instagram DM/comment webhook;
- Facebook lead CSV or API;
- website form;
- property portal import;
- supervised chat export backfill;
- manual Add Lead;
- CSV import.

P0 requirements:

| ID | Requirement |
|---|---|
| LEAD-01 | All inbound leads enter staging before live CRM commit |
| LEAD-02 | Normalize phone identity and block duplicate creation by phone/org |
| LEAD-03 | Preserve source channel, campaign, ad set, form, landing page when available |
| LEAD-04 | Classify buyer/renter/seller/investor/unknown |
| LEAD-05 | Extract budget, area, property type, timeline, financing when available |
| LEAD-06 | Never hallucinate missing budget/area/timeline |
| LEAD-07 | Assign owner/branch/agent using explicit routing rules |
| LEAD-08 | Set `next_action_at` or flag missing next action |

### Module C — WABA inbox and manual reply

P0 requirements:

| ID | Requirement |
|---|---|
| WABA-01 | Receive WABA inbound events and stage them |
| WABA-02 | Show manual inbox with lead summary |
| WABA-03 | Suggest deterministic reply drafts |
| WABA-04 | Allow operator manual send only when policy permits |
| WABA-05 | Enforce 24-hour window/template rules |
| WABA-06 | Audit every send attempt |
| WABA-07 | Do-not-contact blocks send |
| WABA-08 | No webhook-triggered auto-send in MVP |

### Module D — Listing database

P0 requirements:

| ID | Requirement |
|---|---|
| LIST-01 | Store listing title, area, price, type, LT/LB, KT/KM, ownership, listing status |
| LIST-02 | Preserve raw source text and source evidence where imported |
| LIST-03 | Detect same-agent same-unit reposts |
| LIST-04 | Track effective price and price changes |
| LIST-05 | Support status: active, hot, hold, sold, stale, duplicate, review |
| LIST-06 | Support website-publish fields but do not require website sync for MVP |
| LIST-07 | Search by area, budget, specs, type, nearby/fallback area |

### Module E — Buyer request database

P0 requirements:

| ID | Requirement |
|---|---|
| BUY-01 | Store buyer/renter requests from leads/imports |
| BUY-02 | Extract budget min/max, area, property type, specs, timeline, financing |
| BUY-03 | Preserve raw request text and source evidence |
| BUY-04 | Search buyer/renter/request by area/budget/specs |
| BUY-05 | Link request to CRM contact when identifiable |
| BUY-06 | Keep ambiguous requests in review instead of fabricating data |

### Module F — Matching engine

P0 requirements:

| ID | Requirement |
|---|---|
| MATCH-01 | Match buyer request to listings by area, budget, type, specs |
| MATCH-02 | Explain every score component |
| MATCH-03 | Separate owned listings from market fallback listings |
| MATCH-04 | Hide sold listings by default, but show sold evidence in valuation contexts |
| MATCH-05 | Allow one-click recommendation draft, not auto-send |
| MATCH-06 | Track recommendation sent/manual action outcome |

### Module G — Follow-up and survey action loop

P0 requirements:

| ID | Requirement |
|---|---|
| ACT-01 | Every qualified lead must have next action |
| ACT-02 | Track follow-up due, overdue, done, snooze, nurture, closed lost |
| ACT-03 | Track survey booked, survey today, survey done, post-survey follow-up |
| ACT-04 | Agents can mark done with outcome |
| ACT-05 | Manager sees overdue and SLA violations |
| ACT-06 | Every action mutation writes audit |

### Module H — Sold comps and deal radar

P0 requirements:

| ID | Requirement |
|---|---|
| SOLD-01 | Store sold evidence in separate sold-comps table |
| SOLD-02 | Sold comps never become active listings |
| SOLD-03 | Compare active listings to sold comps by area/spec/window |
| SOLD-04 | Output verdicts: insufficient, under-market strong/weak, fair, overpriced, review |
| SOLD-05 | Display confidence and excluded comps |
| SOLD-06 | Include no-guaranteed-valuation disclaimer |

### Module I — Meta Ads quality loop

P1 requirements:

| ID | Requirement |
|---|---|
| ADS-01 | Ingest Meta Ads CSV/API snapshots |
| ADS-02 | Join ad source/ad set to CRM lead evidence |
| ADS-03 | Report CPL, CTR, lead volume, survey evidence, close evidence |
| ADS-04 | Recommend review/keep/kill, but no budget mutation |
| ADS-05 | Show area momentum vs ad source quality |

### Module J — Dashboards

Agent dashboard:

- inbox;
- today actions;
- lead drawer;
- match panel;
- survey queue;
- quick note/follow-up/done;
- mobile-first.

Manager dashboard:

- pending review;
- no next action;
- overdue by agent;
- survey pipeline;
- agent SLA;
- buyer demand vs listing supply;
- branch leakage score;
- top deal radar.

HQ dashboard:

- branch comparison;
- source ROI;
- conversion funnel;
- revenue forecast;
- data quality;
- WABA health;
- support/implementation health.

### Module K — AI copilot

P1 requirements:

| ID | Requirement |
|---|---|
| AI-01 | Generate review-only reply drafts |
| AI-02 | Summarize conversation and extract facts |
| AI-03 | Suggest next question and objection-handling path |
| AI-04 | Explain matches |
| AI-05 | Generate manager coaching notes |
| AI-06 | Never send without human-approved action |
| AI-07 | Respect do-not-contact and policy |
| AI-08 | Log prompt, context class, output metadata, and model version |

## Metrics

### Operational metrics

- lead staging count;
- pending WABA review;
- no-next-action count;
- overdue action count;
- response SLA;
- survey scheduled;
- survey completed;
- post-survey follow-up completion;
- match usage rate;
- recommendations sent;
- data-quality error count.

### Business metrics

- lead-to-qualified;
- qualified-to-survey;
- survey-to-offer;
- offer-to-close;
- source ROI;
- agent productivity;
- branch pipeline value;
- commission forecast;
- leakage recovered proxy.

## MVP scope

### Branch Pilot MVP

Must include:

- org/branch/agent role model;
- lead intake staging;
- manual WABA inbox;
- listing import/search;
- buyer request import/search;
- buyer-listing match;
- daily action board;
- survey/follow-up queues;
- manager dashboard;
- sold-comps basic report;
- audit log;
- no autonomous send.

Out of MVP:

- full website publishing;
- native mobile apps;
- full e-signature;
- commission payroll;
- fully autonomous AI qualification;
- multi-country tax/legal handling;
- public property portal.

## Acceptance criteria for pilot

Within 45–60 days, the branch pilot must show:

1. 90%+ new leads are captured/staged.
2. 90%+ qualified leads have `next_action_at`.
3. WABA pending review is visible and reduces week over week.
4. Agents can search listings and buyer requests.
5. Matching engine returns explainable candidates.
6. Manager can see overdue follow-ups by agent.
7. No client-facing message is sent without explicit manual operator action.
8. Every mutation has audit evidence.
9. No sold-comps data contaminates active listing search.
10. No claims of guaranteed closing or guaranteed valuation.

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
