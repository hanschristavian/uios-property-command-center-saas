# Pilot Demo Script

Date: 2026-05-22

## Demo posture

This demo is an internal/friendly branch pilot flow. It is not a production launch and it must be presented with the product safety boundaries intact:

- WABA is receive-only/dev-ingest in this MVP.
- Draft approval does not send a message.
- There is no Meta API call.
- There is no live LLM call.
- Imports are supervised paste/JSON backfill, not scraping.
- Every meaningful write is audited.

## 1. Start local context

Run:

```bash
make boot-check
make seed-demo
```

If Docker/Postgres are unavailable, explain the local blocker and use the SQLite-backed tests or an already-running API instance for UI walkthrough.

Use dev headers:

```text
X-Organization-Id: 00000000-0000-0000-0000-000000000001
X-Actor-Id: 00000000-0000-0000-0000-000000000101
X-Branch-Id: 00000000-0000-0000-0000-000000000201
```

## 2. Dashboard overview

Open `/dashboard`.

Show:

- lead temperature summary;
- overdue follow-ups;
- survey tasks;
- waiting approval count;
- Agent Action Queue;
- latest WABA inbound records;
- blocked states.

Message: this is the daily agent cockpit, not a generic CRM landing page.

## 3. Agent Action Queue

On `/dashboard`, show one due action.

Point out:

- action type and target lead/conversation/task;
- `why_am_i_seeing_this` summary;
- due reason and due time;
- blocked reason if present;
- controls: Done, Snooze 7d, Snooze 30d, Nurture 90d, Suppress.

Click `Done` on a safe demo action.

Explain:

- this updates the SaaS action-state ledger and audit trail;
- it prevents repeatedly surfacing the handled action;
- no client message is sent by any action-queue control.

## 4. Add or import lead

Open `/imports`.

Select `Leads`, run `Preview`, then `Commit Valid Rows`.

Explain:

- preview creates import evidence only;
- duplicate phone rows are blocked or skipped;
- commit requires an `import_job_id`;
- source evidence can include `source_message_key`, `source_chat`, `source_hash`, and `import_batch_id`;
- row-level results remain auditable.

## 5. Import listing

Open `/imports`.

Select `Listings`, run `Preview`, then `Commit Valid Rows`.

Show `/listings`.

Explain:

- listings include area, price, type, LT/LB, bedrooms/bathrooms, freshness, and status;
- detail view shows source evidence such as source chat, timestamp, confidence, source message key, import batch, and raw source text collapsed under Source evidence;
- list view only shows evidence summary and does not dump raw post text;
- this is supervised backfill, not WhatsApp scraping.

## 6. Import buyer request

Open `/imports`.

Select `Buyer Requests`, run `Preview`, then `Commit Valid Rows`.

Show `/buyer-requests`.

Explain:

- buyer/renter demand becomes searchable and matchable;
- parsing is deterministic and explainable.
- request type is first-class: `BUYER`, `RENTER`, or `UNKNOWN`;
- buyer search excludes renter rows by default;
- renter search must be explicit;
- `UNKNOWN` requires review or `include_unknown=true`.

## 7. Search parity

Show API-backed search behavior:

- listing search by area + budget through `/search/listings`;
- full/raw context through `/search/listings/full`;
- buyer request search through `/search/buyer-requests`;
- sold-comp evidence search through `/search/sold-comps` if demo data exists.

Explain:

- search uses deterministic area normalization, budget parsing, fallback ladders, duplicate/repost collapse, and sold suppression;
- raw context is only exposed in explicit full/detail contexts.

## 8. Run match

Open `/buyer-requests`.

Click `Run Match` on the selected request.

Open `/matches`.

Show:

- ranked match candidates;
- score;
- confidence;
- positive evidence;
- blocked reasons if any.

Message: no LLM is required for this first matching workflow.

## 9. Show sold comps and deal radar

Open `/deal-radar`.

Show:

- best active deals;
- fair negotiation;
- overpriced;
- insufficient evidence.

Say clearly: this is decision support, not a guaranteed valuation or formal appraisal.

## 10. Ingest WABA dev message

Use API dev ingest:

```bash
curl -X POST http://localhost:8000/waba/webhook/dev-ingest \
  -H 'Content-Type: application/json' \
  -H 'X-Organization-Id: 00000000-0000-0000-0000-000000000001' \
  -H 'X-Actor-Id: 00000000-0000-0000-0000-000000000101' \
  -d '{"body":"Ada rumah Mulyosari budget 1.5M?"}'
```

Open `/waba-inbox`.

Show:

- conversation appears;
- inbound message is stored;
- lead summary extracts area/budget where available;
- no auto-reply happens.

## 11. Create deterministic draft and approval

On `/waba-inbox`, click `Create Draft`, then `Submit Approval`.

Open `/approvals`.

Click approve or reject.

Explain:

- the draft is deterministic Indonesian text, not a live LLM call;
- approval updates draft state only;
- approval is not a send action;
- there is no send endpoint in the MVP.

Confirm in the UI/API:

- draft status is `DRAFT`, `WAITING_APPROVAL`, `APPROVED`, or `REJECTED`;
- `outbound_sent=false`;
- no Meta API call occurs.

## 12. Show audit log

Open API:

```bash
curl http://localhost:8000/audit-logs \
  -H 'X-Organization-Id: 00000000-0000-0000-0000-000000000001'
```

Point out audit entries for imports, matches, WABA ingest, drafts, and approvals.

## 13. Manager dashboard

Open `/manager`.

Show:

- branch context;
- overdue follow-ups;
- survey tasks;
- approvals pending;
- WABA needs reply;
- match opportunities;
- deal radar counts;
- import quality warnings;
- agent workload.
- due action count and hidden handled actions where available.

## 14. HQ dashboard

Open `/hq`.

Show:

- tenant branch comparison;
- pipeline rollup;
- active listing supply;
- buyer request demand;
- area supply/demand;
- sold comp evidence count by area.

## 15. Blocked outbound policy

Show:

- global `Send Disabled` indicator;
- WABA draft panel disabled send button;
- approval panel disabled send button;
- route scan/test confirms no send endpoint.

Close the demo with: UIOS is a property sales intelligence and deal recovery command center. It improves visibility and operator discipline without bypassing human approval.
