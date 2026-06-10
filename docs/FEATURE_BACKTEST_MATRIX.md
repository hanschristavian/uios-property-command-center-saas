# Feature Backtest Matrix

Date: 2026-05-26

Purpose: define the demo-critical regression surface for Slice 11.5 before a friendly pilot prospect sees the product.

Status labels:

- `PASS`: covered by automated backtest/readiness checks.
- `WARN_MANUAL_BROWSER_QA_REQUIRED`: HTTP/build/API checks pass, but a human should still inspect the rendered browser.
- `BLOCKED`: must be fixed before demo.

| Feature | Layer | Backtest method | Expected result | Safety check | Status |
|---|---|---|---|---|---|
| Docker Compose config | Infra | `./scripts/deployment_readiness_check.sh` | Compose config parses | No secret-dependent startup | PASS |
| Postgres reachable | Infra | `./scripts/pilot_readiness_check.sh` and deployment check | DB connection verified when local DB is running | DB unavailability is explicit, not hidden | PASS |
| Redis reachable | Infra | Deployment readiness/local compose check | Redis service available for local pilot path | No external cloud dependency | PASS |
| Alembic head | Infra | Deployment readiness Alembic current/head check | Current revision is at head | Migration failure blocks readiness | PASS |
| Seed demo idempotent | Infra | `make seed-demo` through readiness scripts | Seed can rerun without duplicating required demo rows | Demo seed only, no customer data | PASS |
| Backup/restore verified | Infra | `backup_postgres_demo.sh`, `restore_postgres_demo.sh`, `verify_postgres_restore.sh` | Core counts match after restore | Never resets unknown production DB | PASS |
| Missing tenant fails closed | API safety | `test_feature_backtest_matrix.py` plus tenant tests | Missing `X-Organization-Id` returns 400 | No tenantless data access | PASS |
| Missing actor on write fails closed | API safety | `test_feature_backtest_matrix.py` plus approval/tenancy tests | Write without `X-Actor-Id` returns 400 | No unaudited writes | PASS |
| Org A cannot read Org B | API safety | `test_feature_backtest_matrix.py` plus tenant tests | Cross-tenant detail returns 404 / list excludes row | Tenant boundary enforced server-side | PASS |
| No old UIOS runtime dependency | Safety | SaaS health/readiness scans | No runtime import/reference from old UIOS repo | Old repo remains read-only reference | PASS |
| No send endpoint | Safety | FastAPI route scans and API backtest | No `/send`, `/messages/send`, `/waba/send`, `/auto-reply` route | Human-approved outbound only | PASS |
| No secrets | Safety | Readiness secret scan | No real-looking tokens or keys in repo | `.env.example` placeholders only | PASS |
| Budget parser cases | Property core | `packages/property_core/tests` | `1.5M`, `1,5M`, `1500jt`, `800jt-1.5M`, `80-120jt` parse deterministically | No LLM call | PASS |
| Area parser cases | Property core | `packages/property_core/tests` | Surabaya Timur/Barat, Pakuwon, Citraland, Mulyosari, Dharmahusada normalize | Unknown/ambiguous areas warn/fail closed | PASS |
| Listing parser | Property core/API import | Parser tests and feature backtest import | Price, LT/LB/KT/KM, area, raw source text are captured | Ambiguous text is warning/rejected | PASS |
| Buyer/renter parser | Property core/API import | Parser tests and feature backtest import | Budget, area, request type, KPR/cash, timeline captured | No guessed fields without warning | PASS |
| Lead import preview no mutation | API import | Import tests and feature backtest | Preview writes import evidence only | Commit requires `import_job_id` | PASS |
| Listing import preview no mutation | API import | `test_feature_backtest_matrix.py` | Business listing count unchanged before commit | Preview cannot silently mutate CRM | PASS |
| Buyer request import preview no mutation | API import | Import tests | Preview rows only | Commit requires evidence | PASS |
| Sold comp import preview no mutation | API import | Import tests | Preview rows only | Sold comps stay separate from active listings | PASS |
| Commit valid rows only | API import | Import tests and feature backtest | VALID rows committed; skipped/rejected rows stay staged | Audit logs written | PASS |
| Source evidence stored | API/data | Source evidence tests and feature backtest | Message key, raw text, batch id, hash/fingerprint persisted | List endpoints hide raw text | PASS |
| Raw text list/detail policy | API/data | `test_feature_backtest_matrix.py` | List shows `has_raw_post_text`; detail may show raw evidence | Avoids bulk raw data dumps | PASS |
| Sold comp never creates active listing | API/data | Import tests and feature backtest | Sold comp commit does not increase listing count | No sold evidence pollution | PASS |
| Listing search area+budget | Search | Search parity/API tests | Matching listings returned for area and budget | Results bounded | PASS |
| Listing full/raw context | Search | Search parity/API tests | Full search can return raw context where requested | Raw context is intentional | PASS |
| Buyer search excludes renter by default | Search | Request type tests and feature backtest | Buyer search omits renter demand | Sale/rent workflows separated | PASS |
| Renter search explicit | Search | Request type tests and feature backtest | `request_type=RENTER` returns renter requests | No accidental buyer pollution | PASS |
| UNKNOWN request gating | Search | Request type tests | UNKNOWN only appears with `include_unknown=true` | Ambiguous demand is labeled | PASS |
| Sold comp search | Search | Search parity tests | Sold comp evidence search is available | Decision support only | PASS |
| Buyer request to listing match | Matching | Feature backtest | Match persisted with score and explanation | No LLM call | PASS |
| Renter blocked from sale listing | Matching | Feature backtest/request type tests | Renter request does not create sale listing match by default | Prevents wrong workflow action | PASS |
| Agent action appears | Agent workflow | Agent action tests and feature backtest | Due lead/task/WABA action appears | Branch scoped | PASS |
| Operator leakage dashboard | Dashboard | Analytics regression, feature backtest, in-app browser QA | Branch-scoped unowned/stale/import-warning queues render on `/dashboard` | Reporting only; no hidden CRM mutation | PASS |
| `why_am_i_seeing_this` present | Agent workflow | Agent action tests and feature backtest | Action explains trigger | Operator can audit reason | PASS |
| Done hides action | Agent workflow | Agent action tests and feature backtest | Done item no longer repeats | Audit log written | PASS |
| Snooze hides until later | Agent workflow | Agent action tests | Snoozed action hidden | No client message sent | PASS |
| Nurture changes cadence | Agent workflow | Agent action tests | Nurture suppresses for 90 days | Audit log written | PASS |
| Suppress hides item | Agent workflow | Agent action tests | Suppressed item hidden | Audit log written | PASS |
| WABA dev ingest | Messaging | WABA tests and feature backtest | Conversation/message/event/audit created | Receive-only; no Meta API | PASS |
| WABA lead summary | Messaging/property core | WABA lead summary tests and feature backtest | Budget/area extracted | No live LLM | PASS |
| Deterministic Indonesian draft | Messaging | WABA tests and feature backtest | Draft body generated without manual body | Draft only | PASS |
| Approval lifecycle | Messaging | WABA approval tests and feature backtest | Submit/approve/reject persist state | `outbound_sent=false` | PASS |
| Deal radar value check | Sold comps | Deal radar tests and feature backtest | Labels and sections render | Disclaimer required | PASS |
| Source evidence in deal radar/listing/request | UI/API | Source evidence tests and UI route checks | Evidence visible in detail/compact views | Raw detail only | PASS |
| Dashboard UI routes | Frontend | Playwright if available; HTTP smoke fallback | Demo routes load 200 and show page headings | No active send controls | WARN_MANUAL_BROWSER_QA_REQUIRED if Playwright unavailable |
| Manager/HQ analytics | API/frontend | Analytics tests and feature backtest | Branch/HQ/agent/area/import summaries exist | Tenant scoped | PASS |
| Pilot packet docs | Docs | Readiness checks and file existence | Walkthrough, safety, feedback, data request, pricing exist | Does not promise paid-pilot readiness | PASS |

Current matrix verdict is generated by `./scripts/run_feature_backtest.sh` and written to `results/feature_backtest/latest.md`.
