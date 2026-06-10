# Demo Rehearsal Checklist

Date: 2026-05-25

Use this immediately before showing UIOS Property Command Center SaaS to a friendly pilot prospect.

## 1. Start Services

From repo root:

```bash
docker compose up -d postgres redis
PYTHONPATH=packages/property_core:apps/api .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8010
NEXT_PUBLIC_API_URL=http://127.0.0.1:8010 NEXT_PUBLIC_DEV_BRANCH_ID=00000000-0000-0000-0000-000000000011 npm --prefix apps/web run dev -- --hostname 127.0.0.1 --port 3000
```

If another API is using port `8000`, do not use it. Use the explicit SaaS API port above.

## 2. Run Readiness And Backtest

```bash
make saas-boot-check
make saas-health-check
./scripts/pilot_readiness_check.sh
./scripts/deployment_readiness_check.sh
./scripts/run_feature_backtest.sh
```

Stop if the feature backtest verdict is `FEATURE_BACKTEST_FAIL`.

## 3. Confirm Seeded Data

```bash
make seed-demo
```

Check that the dashboard has:

- leads by stage;
- overdue follow-ups;
- WABA needs-reply items;
- approvals waiting;
- listings and buyer requests;
- match opportunities;
- deal radar sections.

## 4. Open Routes Manually

Open these in the browser:

- `http://127.0.0.1:3000/dashboard`
- `http://127.0.0.1:3000/imports`
- `http://127.0.0.1:3000/listings`
- `http://127.0.0.1:3000/buyer-requests`
- `http://127.0.0.1:3000/matches`
- `http://127.0.0.1:3000/deal-radar`
- `http://127.0.0.1:3000/waba-inbox`
- `http://127.0.0.1:3000/approvals`
- `http://127.0.0.1:3000/manager`
- `http://127.0.0.1:3000/hq`

Confirm no page shows `api_unavailable`, an application error, or a blank panel where demo data is expected.

## 5. Demo Timing

Recommended 20-30 minute flow:

1. Dashboard and Agent Action Queue: 4 minutes.
2. Imports/source evidence: 4 minutes.
3. Listings and buyer/renter requests: 4 minutes.
4. Matching and explanations: 4 minutes.
5. WABA inbox/draft/approval: 5 minutes.
6. Deal radar and manager/HQ analytics: 5 minutes.
7. Feedback questions: 5 minutes.

## 6. What To Say

Use this positioning:

```text
This is a friendly-pilot command center for property sales teams. It helps agents and managers see what needs action, which buyers match which listings, where source evidence came from, and which inbound messages need human review.
```

Emphasize:

- not a generic CRM;
- source evidence and audit trail;
- deterministic matching and summaries;
- manager visibility into leakage;
- receive-only WABA and draft/approval workflow.

## 7. What Not To Say

Do not promise:

- automatic WhatsApp replies;
- live WABA send;
- live Meta integration;
- live LLM copilot;
- guaranteed sales uplift;
- guaranteed valuation;
- paid-pilot production SLA;
- production deployment without staging/support gates.

## 8. Safety Claims

It is safe to say:

- no send endpoint exists in this MVP;
- approval does not send a message;
- action queue controls do not message clients;
- WABA is receive-only/dev-ingest for demo;
- imports are supervised preview/commit, not scraping;
- deal radar is decision support only, not an appraisal.

## 9. Known Limitations

- Manual browser QA is still required if Playwright is unavailable.
- Friendly pilot is not paid-branch-pilot readiness.
- Live WABA send, Meta API, live LLM, billing, and production monitoring are out of scope.
- Staging deployment and external alert drills are still paid-pilot gates.

## 10. Stop Conditions

Stop the demo if any of these happen:

- any send endpoint or active send button appears;
- dashboard fails to load;
- imports fail to preview or commit demo rows;
- WABA draft approval appears to send a message;
- deal radar lacks the not-guaranteed-valuation disclaimer;
- source evidence is missing from demo records;
- manager dashboard is blank due to error;
- readiness/backtest checks fail;
- tenant or actor guard fails open.
