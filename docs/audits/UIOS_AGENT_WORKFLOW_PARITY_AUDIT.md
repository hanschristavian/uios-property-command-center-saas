# UIOS Agent Workflow Parity Audit

Date: 2026-05-22

Purpose: document Slice 7.6 parity work for the real local UIOS agent workflow. The old UIOS repo was inspected read-only. The SaaS repo now carries the ported behavior directly and has no runtime dependency on `/Users/hanschristavian/unified-income-os`.

## Reference Files Inspected

- `/Users/hanschristavian/unified-income-os/UIOS_MEMORY.md`
- `/Users/hanschristavian/unified-income-os/config/area_aliases.json`
- `/Users/hanschristavian/unified-income-os/config/area_search_fallbacks.json`
- `/Users/hanschristavian/unified-income-os/config/uios_loop_policy.json`
- `/Users/hanschristavian/unified-income-os/config/uios_status.json`
- `/Users/hanschristavian/unified-income-os/config/approval_queue.json`
- `/Users/hanschristavian/unified-income-os/config/telegram_routes.json`
- `/Users/hanschristavian/unified-income-os/config/whatsapp_listing_groups.json`
- `/Users/hanschristavian/unified-income-os/shared/property_budget.py`
- `/Users/hanschristavian/unified-income-os/shared/request_budget.py`
- `/Users/hanschristavian/unified-income-os/shared/area_normalizer.py`
- `/Users/hanschristavian/unified-income-os/shared/area_search_fallbacks.py`
- `/Users/hanschristavian/unified-income-os/shared/listing_price.py`
- `/Users/hanschristavian/unified-income-os/shared/chat_importer.py`
- `/Users/hanschristavian/unified-income-os/shared/sold_comp_value.py`
- `/Users/hanschristavian/unified-income-os/shared/property_action_status.py`
- `/Users/hanschristavian/unified-income-os/shared/lead_csv_import.py`
- `/Users/hanschristavian/unified-income-os/shared/waba_webhook.py`
- `/Users/hanschristavian/unified-income-os/shared/reply_coach.py`
- `/Users/hanschristavian/unified-income-os/telegram_bot/listings.py`
- `/Users/hanschristavian/unified-income-os/telegram_bot/router.py`
- `/Users/hanschristavian/unified-income-os/telegram_bot/commands.py`
- `/Users/hanschristavian/unified-income-os/telegram_bot/operator_bot.py`
- `/Users/hanschristavian/unified-income-os/scripts/import_chat_exports.py`
- `/Users/hanschristavian/unified-income-os/scripts/sold_comp_value_check.py`
- `/Users/hanschristavian/unified-income-os/scripts/property_action_loop.py`
- `/Users/hanschristavian/unified-income-os/scripts/property_action_state.py`
- `/Users/hanschristavian/unified-income-os/scripts/build_property_command_center_data.py`
- `/Users/hanschristavian/unified-income-os/scripts/run_dashboard_action_server.py`
- `/Users/hanschristavian/unified-income-os/scripts/import_lead_csv.py`
- `/Users/hanschristavian/unified-income-os/scripts/property_daily_brief.py`
- `/Users/hanschristavian/unified-income-os/scripts/whatsapp_export_downloads_watcher.py`
- Old tests covering Telegram listing search, chat importer, sold comps, dashboard action server, lead CSV import, property action state, WABA webhook, WABA inbound notifications, reply coach, and daily brief.

## Summary Answers

Old UIOS helps Hans work daily by turning messy property chat/listing/request input into a controlled action queue: normalize area/budget, separate listings from requests and sold comps, search quickly with fallback logic, surface leads needing action, avoid repeatedly showing handled leads, review WABA inbound messages, generate draft-only replies, and expose manager leakage.

Already ported before this slice: core budget parsing, MVP area aliases, listing/request parsing, deterministic matching, sold-comp value labels, search primitives, WABA receive-only ingest, draft/approval lifecycle, supervised import preview/commit, branch/HQ analytics.

Ported in Slice 7.6: config-driven old area taxonomy and fallback package data, old-style action-state helpers and DB-backed agent action service, WABA lead summary and suggested reply, stronger search endpoint parameters, import preview for lead text and sold-comp text, and an end-to-end agent workflow test.

Ported in Slice 7.7: first-class source-evidence DB columns, sold-comp fingerprints/source keys, buyer/renter/unknown request type, import commit evidence persistence, buyer/renter-safe search and matching behavior, dashboard agent action controls, manager action leakage summary, and source-evidence UI panels.

Still missing or partial: full old chat-export classifier breadth, old Reply Coach wiki retrieval, old Telegram command text rendering, old local dashboard orchestration, and production-grade Postgres/Docker verification.

Friendly pilot blockers to clear next: confirm Docker/Postgres/Alembic/seed, run Slice 8 pilot readiness, and verify onboarding/support runbooks.

Paid pilot blockers: backups, support runbook drills, staging/prod deploy, tenant provisioning, WABA official config gates, monitoring, and client onboarding.

## Workflow Table

| Old UIOS agent workflow behavior | Old file/test evidence | SaaS current file | Current status | Port priority | Decision |
|---|---|---|---|---|---|
| Phone normalization for lead intake handles `0`, `8`, `62`, and `+62` variants and dedupes by phone identity. | `shared/lead_csv_import.py`, `tests/test_import_lead_csv.py` | `apps/api/app/main.py`, `apps/api/app/tests/test_import_agent_workflow.py` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | SaaS lead import normalizes duplicate phones to digits and blocks duplicate preview/commit. Full plus-prefixed display formatting remains later UI/API polish. |
| Lead intake preserves source channel/evidence and does not guess missing fields. | `shared/lead_csv_import.py`, `scripts/property_action_state.py`, `tests/test_property_action_state.py` | `import_jobs`, `import_files`, `import_rows`, contacts/leads source fields, `apps/api/app/main.py` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Import preview and commit persist source hashes, source message keys, raw inbound text, import batch id, and row-level warnings. Parsed lead text stores parsed request notes; no guessed area/budget is written if parser cannot identify it. |
| Lead text extracts budget, area, timeline, KPR/cash and creates a next action. | `shared/request_budget.py`, `scripts/property_action_loop.py` | `apps/api/app/main.py`, `packages/property_core/property_core/buyer_request_parser.py` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Text lead preview parses request fields and sets `next_action_at` for follow-up. |
| HOT/WARM/COLD or score behavior is deterministic and conservative. | Dashboard/action state builders | `apps/api/app/main.py`, dashboard repositories | PORTED_PARTIAL | P1_FRIENDLY_PILOT | Imported text leads become HOT when budget and area are known, WARM otherwise. Full old priority scoring can be expanded after pilot readiness checks. |
| Sale budget parser handles `1.5M`, `1,5M`, `1500jt`, `800jt-1.5M`, `800-1.5M`, `max 2M`, `di bawah 2M`, and `M` as miliar. | `shared/property_budget.py`, `shared/request_budget.py` | `packages/property_core/property_core/budget_parser.py` | PORTED_EXACT | P0_AGENT_WORKFLOW | Covered by Slice 7.5 parity tests and reused by WABA/import/search. |
| Rent budget parser handles `80-120jt` as rent context and warns when yearly/rent context is unclear. | `shared/request_budget.py`, chat importer tests | `budget_parser.py`, `buyer_request_parser.py`, `buyer_requests.request_type` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Rent context works in parser/search fixtures. Slice 7.7 added first-class request type so API filtering preserves buyer/renter distinction. |
| Area parser uses full macro/group/micro config, most-specific match, and fail-closed ambiguous behavior. | `shared/area_normalizer.py`, `config/area_aliases.json` | `packages/property_core/property_core/data/area_aliases.json`, `area_normalizer.py` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Old config copied into package data. Supplemental operator shorthand keeps `Pakuwon`, `Citraland`, `Klampis`, and `Gunawangsa` behavior stable. |
| Area fallback ladder is config-driven. | `shared/area_search_fallbacks.py`, `config/area_search_fallbacks.json` | `packages/property_core/property_core/data/area_search_fallbacks.json`, `search_engine.py` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | SaaS no longer hardcodes the MVP fallback subset. |
| Listing parser extracts latest/final price, rejects stale price context, handles price per m2 for land, LT/LB/KT/KM, area, type, agent phone/name, and ambiguous blobs. | `shared/chat_importer.py`, `shared/listing_price.py`, `tests/test_chat_importer.py` | `listing_parser.py`, import preview | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Core parsing is ported. Chat-export batch segmentation remains partial and supervised import only. |
| Listing search applies area+budget, macro fallback, effective price, sold suppression, duplicate/repost collapse, full/raw context mode, and broad-search guard. | `telegram_bot/listings.py`, `tests/test_telegram_listings.py` | `search_engine.py`, `/search/listings`, `/search/listings/full`, listing source fields | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Search primitives support these behaviors. Slice 7.7 added DB columns for source message keys, raw text, duplicate/repost groups, and sold suppression keys. |
| Buyer/renter/request search separates buyer/renter, budget and area filters, KPR/cash, urgency/timeline. | `telegram_bot/listings.py`, `shared/chat_importer.py` | `search_engine.py`, `/search/buyer-requests`, `/search/requests`, `buyer_requests.request_type` | PORTED_GOOD_FOR_MVP | P1_FRIENDLY_PILOT | Buyer-only search excludes renters by default. Renter search is explicit. `UNKNOWN` is hidden unless `include_unknown=true`. |
| Matching explains budget overlap, area exact/macro/fallback, property type, spec fit, and blocked reasons. | Telegram search/match behavior | `match_engine.py`, `/matches/run` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Deterministic match explanations persist. Owned-first/market-fallback is not represented yet. |
| Sold comps stay separate from active listings and produce conservative deal radar verdicts with source evidence, included/excluded reasons, and disclaimer. | `shared/sold_comp_value.py`, `tests/test_sold_comp_value.py` | `sold_comp_value.py`, sold-comp APIs, deal radar, sold-comp source fields | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Source keys, raw evidence, source listing links, fingerprints, evidence type, and disclaimers are now first-class fields. Sold-comp imports do not create active listings. |
| CRM action state supports next_action_at due/overdue, done, snooze, nurture, suppressed, not buying this year, closed lost, stable action_id, and "Why am I seeing this?". | `shared/property_action_status.py`, `scripts/property_action_loop.py`, `tests/test_property_action_state.py` | `packages/property_core/property_core/action_state.py`, `apps/api/app/services/agent_action_service.py`, `/agent/actions/today` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Ported with DB audit-log-backed status ledger instead of old JSON file. Endpoints cover done/snooze/nurture/suppress. |
| Action suppression prevents repeated handled leads and uses contact keys. | `shared/property_action_status.py` | `action_state.py`, `agent_action_service.py` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Exact stable action suppression and contact-key helper are ported. Cross-branch suppression is constrained by tenant/branch context. |
| WABA inbound receives messages, builds lead summary, suggests Indonesian reply, and remains draft-only. | `scripts/build_property_command_center_data.py`, WABA tests | `waba_lead_summary.py`, `/conversations/{id}/lead-summary`, `/conversations/{id}/draft-reply` | PORTED_GOOD_FOR_MVP | P0_AGENT_WORKFLOW | Deterministic summary extracts area/budget/KPR/timeline/use-case. Draft creation uses suggested reply but never sends. |
| WABA approval queue blocks outbound unless human approves, and approval still does not send in MVP. | `config/uios_loop_policy.json`, WABA dashboard code | approval routes, WABA docs/tests | PORTED_EXACT | P0_AGENT_WORKFLOW | No send endpoint exists. Approval changes draft state and returns `outbound_sent=false`. |
| Do-not-contact guard disables outbound and keeps the action visible as blocked. | `scripts/property_action_state.py`, `tests/test_property_action_state.py` | `agent_action_service.py`, `safety.py`, `AgentActionQueue.tsx` | PORTED_GOOD_FOR_MVP | P1_FRIENDLY_PILOT | Action payloads include `blocked_reasons`; frontend disables controls and shows the blocked reason. |
| Manager leakage visibility covers leads without next action, overdue follow-ups, WABA pending review, unowned/stale leads, survey follow-up, import warnings, workload, blocked items. | Dashboard/action data builders | `dashboard_repository.py`, analytics endpoints, action service | PORTED_GOOD_FOR_MVP | P1_FRIENDLY_PILOT | Repository analytics cover most leakage. Action queue adds agent-level reasons. Stale/unowned detail can be expanded for friendly pilot UI. |

## Intentional SaaS Differences

- SaaS uses DB repositories/services and audited API mutations instead of old CSV ledgers and JSONL action files.
- SaaS WABA remains receive, draft, approval, and blocked outbound only. Old manual send helpers are not ported.
- SaaS APIs return typed JSON instead of Telegram command text. Telegram routes/topics remain reference-only.
- SaaS imports are supervised JSON/text preview/commit. Old WhatsApp export watchers are policy/reference only, not runtime automation.
- SaaS uses package-local copies of old area configs. It never reads `/Users/hanschristavian/unified-income-os/config/*.json` at runtime.
- Old Reply Coach retrieval over Hans conversation wiki is not ported; Slice 7.6 uses deterministic WABA summary/reply only and no live LLM.
- Old local LaunchAgent/tmux/reactive orchestration is not ported.

## Before Friendly Pilot

- Add manager leakage detail for unowned/stale/no-next-action leads.
- Verify Docker/Postgres/Alembic/seed locally or in a clean environment.
- Run Slice 8 readiness, onboarding, and demo-script checks.

## Before Paid Pilot

- Run Slice 8 readiness and demo package.
- Add backup/restore drills, staging/prod deployment, tenant provisioning, support workflow, and official WABA config gates.
- Add production monitoring and client onboarding artifacts.

## Slice 7.7 Verdict

`AGENT_WORKFLOW_PARITY_GOOD_FOR_FRIENDLY_PILOT`

Reason: the agent-critical deterministic loop now exists in SaaS code: import/request parsing, config-driven area/search, DB-backed action queue with suppression, WABA lead summary/suggested reply, source-evidence persistence, buyer/renter-safe search, action queue UI, draft/approval/no-send enforcement, and end-to-end tests. It is not `STRONG` yet because full old chat-export classifier breadth, old Reply Coach retrieval, and production DB verification remain.
