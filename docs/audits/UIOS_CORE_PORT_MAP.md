# UIOS Core Port Map

Date: 2026-05-22

Purpose: document the Slice 7.5 parity audit between the reference-only local UIOS repo and this SaaS repo. The old repo remains read-only and is not imported at runtime.

## Files Inspected

Reference-only old UIOS files:

- `/Users/hanschristavian/unified-income-os/UIOS_MEMORY.md`
- `/Users/hanschristavian/unified-income-os/shared/property_budget.py`
- `/Users/hanschristavian/unified-income-os/shared/request_budget.py`
- `/Users/hanschristavian/unified-income-os/shared/area_normalizer.py`
- `/Users/hanschristavian/unified-income-os/shared/area_search_fallbacks.py`
- `/Users/hanschristavian/unified-income-os/shared/listing_price.py`
- `/Users/hanschristavian/unified-income-os/shared/chat_importer.py`
- `/Users/hanschristavian/unified-income-os/shared/sold_comp_value.py`
- `/Users/hanschristavian/unified-income-os/shared/property_action_status.py`
- `/Users/hanschristavian/unified-income-os/config/area_aliases.json`
- `/Users/hanschristavian/unified-income-os/config/area_search_fallbacks.json`
- `/Users/hanschristavian/unified-income-os/telegram_bot/listings.py`
- `/Users/hanschristavian/unified-income-os/telegram_bot/router.py`
- `/Users/hanschristavian/unified-income-os/telegram_bot/commands.py`
- `/Users/hanschristavian/unified-income-os/scripts/import_chat_exports.py`
- `/Users/hanschristavian/unified-income-os/scripts/sold_comp_value_check.py`
- `/Users/hanschristavian/unified-income-os/scripts/property_action_loop.py`
- `/Users/hanschristavian/unified-income-os/scripts/property_action_state.py`
- `/Users/hanschristavian/unified-income-os/scripts/run_dashboard_action_server.py`
- `/Users/hanschristavian/unified-income-os/scripts/build_property_command_center_data.py`
- `/Users/hanschristavian/unified-income-os/tests/test_telegram_listings.py`
- `/Users/hanschristavian/unified-income-os/tests/test_chat_importer.py`
- `/Users/hanschristavian/unified-income-os/tests/test_sold_comp_value.py`
- `/Users/hanschristavian/unified-income-os/tests/test_dashboard_action_server.py`
- `/Users/hanschristavian/unified-income-os/tests/test_import_lead_csv.py`
- `/Users/hanschristavian/unified-income-os/tests/test_property_action_state.py`

## Port Table

| Old UIOS behavior | Old source file/test | New SaaS file | Status | Risk | Action |
|---|---|---|---|---|---|
| Budget parser treats `1.5M`, `1,5M`, `1500jt`, `800jt-1.5M`, `800-1.5M`, and `80-120jt` as Indonesian property amounts. `M` means miliar; unitless left side in `800-1.5M` becomes juta. | `shared/property_budget.py`, `tests/test_telegram_listings.py` | `packages/property_core/property_core/budget_parser.py`, `packages/property_core/tests/test_uios_parity_budget_parser.py` | PORTED_EXACT | Low | Added old-compatible `parse_property_budget_amount`, `parse_property_budget_range`, `parse_property_budget_token`, and `extract_budget_range_from_command`. |
| Request budget parser ignores phone numbers, URLs, LT/LB/KT/KM, parking counts, and size ranges before budget extraction. Max/under budgets produce max-only ranges. Unknown/flexible cues do not create fake numbers. | `shared/request_budget.py`, `tests/test_chat_importer.py` | `packages/property_core/property_core/buyer_request_parser.py`, `packages/property_core/tests/test_uios_parity_buyer_request_parser.py` | PORTED_PARTIAL | Medium | Ported deterministic noise stripping and max/min semantics. Full CSV importer side effects remain SaaS import-layer behavior, not property_core. |
| Area normalization uses canonical macro/group/micro taxonomy and chooses the most specific compatible match. | `shared/area_normalizer.py`, `config/area_aliases.json` | `packages/property_core/property_core/area_normalizer.py`, `packages/property_core/tests/test_uios_parity_area_normalizer.py` | PORTED_PARTIAL | Medium | Ported the SaaS MVP subset for Surabaya Timur/Barat, Pakuwon, Citraland, Mulyosari, Dharmahusada, Manyar, Kertajaya, Klampis, Rungkut, Gunung Anyar, and search-critical fallbacks. Full old taxonomy is not copied wholesale yet. |
| Area fallback ladder expands low-result searches such as Babatan Pratama to Wiyung, Mulyosari to Mulyorejo/Sutorejo/Babatan Pantai, Pakuwon City to nearby East Surabaya areas, and Dharmahusada-side areas to each other. | `shared/area_search_fallbacks.py`, `config/area_search_fallbacks.json`, `tests/test_telegram_listings.py` | `packages/property_core/property_core/search_engine.py`, `packages/property_core/tests/test_uios_parity_search_engine.py` | PORTED_PARTIAL | Medium | Ported deterministic fallback ladder for MVP areas. Full old fallback config should be migrated into DB/config in a later enterprise slice. |
| Listing parser extracts price, LT, LB, KT, KM, area, property type, agent phone/name, and raw context. It fails closed on ambiguous multi-listing blobs. | `shared/chat_importer.py`, `shared/listing_price.py`, `tests/test_chat_importer.py`, `tests/test_telegram_listings.py` | `packages/property_core/property_core/listing_parser.py`, `packages/property_core/tests/test_uios_parity_listing_parser.py` | PORTED_PARTIAL | Medium | Ported final/latest price preference, stale price context rejection, price-per-m2 land derivation, combined `3KT`/`2KM` support, and ambiguous blob warning. Full chat-export persistence remains import-layer work. |
| Buyer/renter/request parser detects buy vs rent, budget, area, property type, KPR/cash, timeline, and intent hints. | `shared/chat_importer.py`, `shared/request_budget.py`, `tests/test_chat_importer.py` | `packages/property_core/property_core/buyer_request_parser.py`, `packages/property_core/tests/test_uios_parity_buyer_request_parser.py` | PORTED_PARTIAL | Low | Ported deterministic text extraction. SaaS stores parsed requests in DB through import/API workflows instead of old CSV ledgers. |
| Listing search filters by budget using effective price, hides rent listings from sale search, suppresses sold listings, collapses duplicate/repost rows, supports raw/full context, and applies area fallback without dropping budget filters. | `telegram_bot/listings.py`, `shared/listing_price.py`, `tests/test_telegram_listings.py` | `packages/property_core/property_core/search_engine.py`, `apps/api/app/main.py`, `apps/api/app/tests/test_search_parity_api.py` | PORTED_PARTIAL | Medium | Added search primitives and API endpoints. MVP search is DB/list based and does not port old CSV snapshot caches, nearby-radius expansion, or Telegram text rendering. |
| Search endpoints/commands: `/search`, `/search_full`, `/buyer_search`, `/renter_search`, `/request_search`; full mode exposes raw listing context separately. | `telegram_bot/listings.py`, `telegram_bot/router.py`, `tests/test_telegram_listings.py` | `GET /search/listings`, `GET /search/listings/full`, `GET /search/buyer-requests`, `GET /search/requests`, `GET /search/sold-comps` | INTENTIONALLY_CHANGED | Low | SaaS exposes JSON APIs instead of Telegram command text. Mapping is documented by endpoint names and parity API tests. |
| Buyer/request search parses area and budget query terms, applies budget/area filtering, and keeps buyer/renter/request concepts separate. | `telegram_bot/listings.py`, `shared/property_budget.py` | `packages/property_core/property_core/search_engine.py`, `GET /search/buyer-requests`, `GET /search/requests` | PORTED_GOOD_FOR_MVP | Low | Slice 7.7 added first-class `request_type`. Buyer search excludes renters by default; renter search is explicit; `UNKNOWN` requires `include_unknown=true`. |
| Matching scores buyer request to listings by budget overlap, area exact/macro, property type, bedroom/bathroom fit, listing freshness/status, and explanation list. | Local UIOS matching/search behavior in `telegram_bot/listings.py` and dashboard data builders | `packages/property_core/property_core/match_engine.py`, `packages/property_core/tests/test_uios_parity_match_engine.py` | PORTED_PARTIAL | Low | Added property type aliases and old-style explainable reasons. Owned-first/market fallback is not represented in current SaaS DB yet. |
| Sold comps are separate evidence rows and must not pollute active listings. Value checks use active sale listings, same canonical area, comparable property type/spec tolerances, included/excluded reasons, conservative confidence labels, grouped sections, and valuation disclaimer. | `shared/sold_comp_value.py`, `tests/test_sold_comp_value.py`, `shared/chat_importer.py` | `packages/property_core/property_core/sold_comp_value.py`, sold-comp DB source fields, `apps/api/app/tests/test_deal_radar.py`, `apps/api/app/tests/test_import_source_evidence.py` | PORTED_GOOD_FOR_MVP | Medium | Ported verdict thresholds, comparability checks, exclusion reasons, disclaimer, and two-comps minimum. Slice 7.7 added sold-comp fingerprints/source keys and import separation tests. |
| CRM action state tracks next action, overdue/done/snooze/nurture/suppressed/not-buying states, stable action ids, and avoids repeatedly surfacing handled leads. | `shared/property_action_status.py`, `scripts/property_action_loop.py`, `scripts/property_action_state.py`, `tests/test_property_action_state.py` | `packages/property_core/property_core/action_state.py`, `apps/api/app/services/agent_action_service.py`, `apps/web/components/AgentActionQueue.tsx` | PORTED_GOOD_FOR_MVP | High | Slice 7.6 ported DB-backed action state; Slice 7.7 exposes the queue and controls in the frontend. Old JSON ledger files are intentionally replaced by audit-log-backed DB status rows. |
| WABA manual workflow reads inbound events, builds deterministic lead summary and suggested reply, keeps auto-reply false, and uses approval/manual surfaces only. | `scripts/build_property_command_center_data.py`, `shared/waba_webhook.py`, WABA tests/docs | `apps/api/app/main.py`, `packages/property_core/property_core/safety.py`, `docs/07_WABA_AND_MESSAGING_POLICY.md` | PORTED_PARTIAL | Medium | SaaS receive-only ingest, draft, approval, and no-send route tests exist. Deterministic old lead-summary/suggested-reply text should be ported next; no live send is allowed. |

## Intentional SaaS Differences

- Old UIOS Telegram command output does not map one-to-one to SaaS API JSON. SaaS exposes typed JSON endpoints and the frontend renders the operator view.
- Old UIOS local CSV snapshot caches and stream prefilters are not copied. SaaS should use repository/service rollups and Postgres indexes.
- Old nearby-radius search and geography index behavior are not ported in Slice 7.5. The MVP ports canonical area and fallback ladder only.
- Old local import side effects remain supervised SaaS import/backfill workflows. No WhatsApp scraping, WhatsApp Web automation, or hidden sync daemon was added.
- Old sold-comp fingerprint suppression has only MVP hooks in property_core search because the current SaaS `sold_comps` table does not yet store every old source key field.
- Old CRM action-state ledger is not copied into property_core because SaaS needs a tenant-safe service that interacts with DB tasks/leads/audit logs.
- Old manual WABA send helpers are not ported. SaaS MVP remains receive, draft, approval, and blocked outbound only.
- Old LaunchAgent/tmux/reactive orchestration is not ported to SaaS.

## Parity Fixtures And Tests

Sanitized fixtures live under:

```text
tests/fixtures/uios_parity/
```

Parity tests live under:

```text
packages/property_core/tests/test_uios_parity_*.py
apps/api/app/tests/test_search_parity_api.py
```

Current parity verdict after Slice 7.5 implementation: `PARITY_GOOD_FOR_MVP`.

Reason: core deterministic budget, area, parser, search, match, and sold-comp behavior was covered for the pilot-critical cases. Full old UIOS parity still needed complete taxonomy migration, DB columns for sold source keys/raw context, action-state suppression service, and deterministic WABA lead-summary suggestion parity.

## Slice 7.6 Agent Workflow Parity Update

Slice 7.6 addressed the highest-impact workflow gaps:

- `packages/property_core/property_core/data/area_aliases.json` and `area_search_fallbacks.json` now carry package-local copies of the old UIOS config.
- `packages/property_core/property_core/area_normalizer.py` now loads the old macro/group/micro taxonomy and preserves most-specific compatible match behavior.
- `packages/property_core/property_core/search_engine.py` now uses the package fallback ladder instead of a hardcoded MVP subset.
- `packages/property_core/property_core/action_state.py` ports old stable action IDs, contact keys, suppress-until semantics, and suppression checks.
- `apps/api/app/services/agent_action_service.py` implements tenant/branch-safe DB-backed agent actions using audit logs as the SaaS action-state ledger.
- `packages/property_core/property_core/waba_lead_summary.py` ports deterministic WABA summary and suggested Indonesian reply behavior from the old dashboard builder.
- WABA draft generation now uses deterministic lead summary when no manual draft body is supplied.
- Import preview now handles lead text and sold-comp text more like the old supervised import workflow.

Remaining core parity gaps after Slice 7.7:

- Full old chat-export classifier breadth is not ported; SaaS remains supervised preview/commit only.
- Old Reply Coach wiki retrieval is not ported; SaaS uses deterministic WABA summary/reply only.
- Production Postgres/Docker/Alembic/seed verification remains blocked in the current local environment.

Current agent workflow parity verdict: `AGENT_WORKFLOW_PARITY_GOOD_FOR_FRIENDLY_PILOT`.
