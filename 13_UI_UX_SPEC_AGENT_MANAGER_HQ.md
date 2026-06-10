# 13 — UI/UX Specification: Agent, Manager, HQ

Date: 2026-05-21

## UX principles

1. Mobile-first for agents.
2. Manager dashboard must show leakage, not vanity charts.
3. Every recommendation must have “why am I seeing this?”
4. Write actions require confirmation.
5. WABA send controls must be explicit and safe.
6. Search and matching must expose raw evidence when needed.
7. Debug/technical details should be available but not dominate sales workflow.

## Agent mobile dashboard

### Home / Today

Cards:

- Needs Reply
- Hot Leads
- Follow-up Due
- Survey Today
- Survey Tomorrow
- Buyer Requests to Match
- Recommended Listings
- Done Today

Each card should show:

- contact name;
- phone/WA link;
- stage;
- score;
- last inbound;
- next action;
- quick buttons: Reply, Match, Survey, Note, Done.

### Lead drawer

Sections:

1. Lead summary
2. Conversation summary
3. Requirements: area, budget, type, KPR/cash, timeline
4. Current stage
5. Next action
6. Matching listings
7. Suggested reply
8. History
9. Audit/safety info collapsed

Actions:

- Generate Draft
- Use Suggestion
- Copy
- Send Manual WABA if allowed
- Open WhatsApp fallback
- Schedule Follow-Up
- Schedule Survey
- Mark Done
- Add Note
- Match Listings

### WABA Inbox mobile

Two-pane mobile behavior:

- inbox list first;
- conversation detail after tap;
- Back button returns to list;
- sticky composer;
- lead summary bottom sheet;
- suggested replies fill textarea only;
- sends require explicit tap.

States:

- Needs Reply
- Replied
- Template Required
- Failed Send
- Ignored
- Do Not Contact

## Agent search UX

Search examples:

- `Pakuwon 1.5-2M rumah`
- `Mulyosari 1-2M LT100`
- `buyer citraland greenlake 2-3M`
- `sold comps Mulyosari 12m`

Results show:

- listing id;
- area;
- price;
- LT/LB/KT/KM;
- status;
- match score;
- source age;
- reason;
- raw context expand.

## Manager dashboard

### Top header

- branch name;
- generated timestamp;
- stale/fresh status;
- WABA health;
- action ledger health;
- import health.

### Primary widgets

1. Pending WABA Review
2. Leads Without Next Action
3. Overdue Follow-ups by Agent
4. Survey Pipeline
5. Agent SLA Ranking
6. Buyer Demand vs Listing Supply
7. Deal Radar
8. Meta Ads Quality
9. Data Quality Issues
10. Weekly Leak Fix Recommendation

### Manager action cards

Each should answer:

- What is wrong?
- Which agent/contact/listing is affected?
- Why does it matter?
- What should manager do?
- What is blocked?

Example:

```text
Leak: 19 WABA messages pending review
Impact: Hot leads may go cold
Action: Assign Budi/Rina/Maya to clear messages today
Safety: no auto-send; agent must approve replies
```

## HQ dashboard

### Views

- branch comparison;
- leads by source;
- survey funnel;
- agent performance;
- commission forecast;
- area demand map;
- inventory supply map;
- under-market opportunity radar;
- data quality by branch;
- WABA health by branch.

### HQ questions answered

- Which branch leaks most leads?
- Which source produces surveys, not just leads?
- Which agents have poor follow-up compliance?
- Which areas have buyer demand but low listing supply?
- Which listings are repeatedly recommended?
- Which under-market opportunities require review?
- Which branches need data cleanup?

## Admin / VA interface

Features:

- import queue;
- duplicate review;
- lead staging;
- listing staging;
- buyer request staging;
- sold comp add/preview;
- data quality checklist;
- audit logs;
- no send buttons unless role permits.

## Recommendation UX

Every match should show:

```text
Match Score: 82/100
Why:
+ Area exact: Pakuwon
+ Budget overlap: buyer 1.5-2B, listing 1.85B
+ Property type match: rumah
+ Specs close: 3KT/2KM
Warnings:
- listing source is 45 days old
- sold-comps evidence insufficient
Next action:
Draft recommendation for owner review
```

## Deal radar UX

Sections:

1. Best active deals vs sold comps
2. Fair / negotiation candidates
3. Overpriced / avoid unless discounted
4. Insufficient sold evidence

Every result includes:

- active listing ask;
- sold comps median;
- delta;
- comp count;
- confidence;
- excluded reasons;
- disclaimer.

## Copywriting tone

Use Indonesian-friendly operational language:

- “Butuh follow-up”
- “Belum ada next action”
- “Siap survey”
- “Butuh review manager”
- “Jangan auto-send”
- “Draft saja — cek dulu”

Keep UI labels consistent in English or Indonesian based on tenant locale.

## UX anti-patterns

- showing raw terminal output as primary UI;
- hiding stale data warnings;
- showing AI drafts as if sent;
- one-click mass send;
- no explanation for match;
- technical webhook/debug state dominating agent view;
- making manager dig through contacts one by one.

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
