# 05 — Data Model and Database Specification

Date: 2026-05-21

## Data model principles

1. Every row is tenant-scoped.
2. Every imported object keeps source evidence.
3. Active listings and sold comps are separate truth layers.
4. Buyer requests and CRM leads are separate but linkable.
5. Actions are append-only where possible.
6. Writes are auditable.
7. AI outputs are stored as suggestions, not truth.
8. Unknown fields remain unknown; never hallucinate business facts.

## Entity relationship overview

```text
organizations
  └─ branches
      ├─ users / agents
      ├─ contacts
      │   ├─ leads
      │   ├─ buyer_requests
      │   ├─ conversations
      │   ├─ interaction_logs
      │   └─ action_items
      ├─ listings
      │   ├─ listing_versions
      │   ├─ listing_source_events
      │   └─ listing_matches
      ├─ sold_comps
      ├─ surveys
      ├─ deals
      ├─ approvals
      └─ dashboards/read_models
```

## Core tables

### organizations

| Column | Type | Notes |
|---|---|---|
| id | uuid | primary key |
| name | text | agency/company name |
| slug | text | unique |
| plan | text | starter/pro/team/enterprise |
| timezone | text | default Asia/Jakarta |
| locale | text | id-ID/en |
| status | text | active/suspended/pilot |
| created_at | timestamptz | |
| updated_at | timestamptz | |

### branches

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | fk organizations |
| name | text | branch name |
| city | text | Surabaya/Jakarta/Bali etc |
| canonical_region | text | optional |
| manager_user_id | uuid | nullable |
| waba_phone_number_id | text | nullable, encrypted ref where needed |
| status | text | active/inactive |
| created_at | timestamptz | |

### users

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | tenant |
| branch_id | uuid | nullable for HQ |
| role | text | owner/hq_admin/branch_manager/agent/admin_va/analyst |
| name | text | |
| email | text | nullable |
| phone_wa | text | normalized, nullable |
| status | text | invited/active/disabled |
| last_login_at | timestamptz | |

### contacts

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | tenant |
| branch_id | uuid | nullable |
| contact_name | text | |
| phone_wa | text | normalized |
| phone_hash | text | for dedupe/privacy |
| ig_handle | text | nullable |
| contact_type | text | buyer/renter/seller/investor/agent/unknown |
| do_not_contact | boolean | default false |
| source_channel | text | WABA/IG/FB/CSV/CHAT_EXPORT/MANUAL |
| owner_user_id | uuid | assigned agent |
| lifecycle_stage | text | new/contacted/qualified/survey_booked/etc |
| lead_score | text | hot/warm/cold/dead |
| next_action_at | timestamptz | nullable but required for qualified leads |
| last_contact_at | timestamptz | nullable |
| notes | text | bounded |
| created_at | timestamptz | |
| updated_at | timestamptz | |

Index:

```sql
unique(org_id, phone_hash) where phone_hash is not null
index(org_id, branch_id, owner_user_id)
index(org_id, next_action_at)
```

### lead_staging

Temporary/staged inbound before CRM commit.

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| branch_id | uuid | nullable |
| source_channel | text | WABA/IG/FB/etc |
| source_event_id | uuid | fk source_events |
| raw_name | text | |
| raw_phone | text | |
| normalized_phone | text | |
| extracted_budget_min | bigint | nullable |
| extracted_budget_max | bigint | nullable |
| extracted_area | text | nullable |
| extracted_timeline_months | int | nullable |
| extracted_financing | text | KPR/CASH/BELUM_TAHU/null |
| missing_fields | jsonb | |
| duplicate_of_contact_id | uuid | nullable |
| requires_review | boolean | true |
| status | text | new/duplicate_review/ready/committed/rejected |
| created_at | timestamptz | |

### listings

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | tenant |
| branch_id | uuid | nullable |
| listing_code | text | external/internal id |
| title | text | |
| canonical_area | text | normalized |
| raw_area | text | source |
| price_idr | bigint | nullable |
| effective_price_idr | bigint | latest parsed |
| property_type | text | rumah/apartemen/ruko/kavling/villa/etc |
| deal_type | text | sale/rent/unknown |
| land_size_m2 | int | nullable |
| building_size_m2 | int | nullable |
| bedrooms | int | nullable |
| bathrooms | int | nullable |
| floors | numeric | nullable |
| ownership_type | text | SHM/HGB/leasehold/etc |
| condition | text | new/second/renovated/unknown |
| listing_status | text | active/hot/hold/sold/stale/duplicate/review |
| owner_contact_id | uuid | nullable |
| agent_contact_id | uuid | nullable |
| source_channel | text | manual/chat_export/portal/developer |
| source_message_key | text | nullable |
| source_chat | text | nullable chat/group/source label |
| source_sender | text | nullable sender label |
| source_timestamp | timestamptz | nullable original message time |
| raw_post_text | text | bounded/source storage |
| import_batch_id | text | supervised import batch |
| source_hash | text | deterministic row/source hash |
| repost_group_key | text | duplicate/repost collapse |
| duplicate_group_key | text | duplicate collapse |
| sold_suppression_key | text | sold comp suppression hook |
| confidence | text | high/medium/low/review |
| source_confidence | text | imported/manual/parser confidence |
| created_at | timestamptz | |
| updated_at | timestamptz | |

Indexes:

```sql
index(org_id, canonical_area)
index(org_id, effective_price_idr)
index(org_id, listing_status)
index(org_id, property_type)
index(org_id, source_message_key)
index(org_id, import_batch_id)
index(org_id, duplicate_group_key)
index(org_id, repost_group_key)
index(org_id, sold_suppression_key)
```

### listing_versions

Used for reposts and price changes.

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| listing_id | uuid | fk |
| version_type | text | import/repost/edit/price_change/status_change |
| previous_price_idr | bigint | nullable |
| new_price_idr | bigint | nullable |
| raw_post_text | text | source |
| source_event_id | uuid | nullable |
| actor_user_id | uuid | nullable |
| created_at | timestamptz | |

### buyer_requests

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | tenant |
| branch_id | uuid | nullable |
| contact_id | uuid | nullable |
| request_type | text | BUYER/RENTER/UNKNOWN |
| canonical_area | text | nullable |
| raw_area | text | nullable |
| budget_min_idr | bigint | nullable |
| budget_max_idr | bigint | nullable |
| property_type | text | nullable |
| land_size_min_m2 | int | nullable |
| bedrooms_min | int | nullable |
| financing_type | text | KPR/CASH/BELUM_TAHU/null |
| timeline_months | int | nullable |
| request_status | text | active/matched/survey/closed/nurture/stale/review |
| raw_request_text | text | |
| source_channel | text | |
| source_message_key | text | nullable |
| source_chat | text | nullable |
| source_sender | text | nullable |
| source_timestamp | timestamptz | nullable |
| raw_post_text | text | source evidence |
| import_batch_id | text | supervised import batch |
| source_hash | text | deterministic source hash |
| duplicate_group_key | text | duplicate guard |
| source_confidence | text | imported/manual/parser confidence |
| assigned_user_id | uuid | nullable |
| created_at | timestamptz | |
| updated_at | timestamptz | |

Slice 7.7 behavior: API list views expose source summary fields and `has_raw_post_text`; detail views may return `raw_post_text`. Buyer-only request search excludes `RENTER` rows by default, renter search requires explicit `request_type=RENTER`, and `UNKNOWN` rows require `include_unknown=true`.

### matches

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| buyer_request_id | uuid | fk |
| listing_id | uuid | fk |
| score | numeric | 0–100 |
| score_breakdown | jsonb | area/budget/spec/exclusions |
| match_status | text | generated/reviewed/recommended/rejected/sent |
| explanation | text | human readable |
| created_by | text | deterministic/ai/manual |
| created_at | timestamptz | |

### sold_comps

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| branch_id | uuid | nullable |
| source_listing_id | uuid | nullable |
| canonical_area | text | |
| sold_price_idr | bigint | required |
| asking_price_idr | bigint | nullable |
| sold_date | date | nullable |
| land_size_m2 | int | nullable |
| building_size_m2 | int | nullable |
| bedrooms | int | nullable |
| bathrooms | int | nullable |
| source_channel | text | manual/chat_export_sold_listings/etc |
| source_message_key | text | nullable |
| source_chat | text | nullable |
| source_sender | text | nullable |
| source_timestamp | timestamptz | nullable original evidence time |
| raw_post_text | text | source evidence |
| import_batch_id | text | supervised import batch |
| source_hash | text | deterministic source hash |
| sold_comp_fingerprint | text | deterministic comp fingerprint |
| source_listing_id | text | optional active listing id reference |
| source_listing_message_key | text | optional source listing message reference |
| evidence_type | text | e.g. broker_group_sold_evidence_unverified |
| valuation_disclaimer_ack | boolean | defaults false |
| confidence | text | verified/unverified/review |
| created_by_user_id | uuid | nullable |
| created_at | timestamptz | |

Sold comps remain separate evidence rows. Import commit must never create an active listing for a sold-comp row.

### import_jobs / import_files / import_rows

Slice 7.7 uses these tables as the supervised evidence ledger for backfill.

| Table | Important fields | Notes |
|---|---|---|
| import_jobs | `source_type`, `import_type`, `status`, `summary`, `source_hash`, `import_batch_id` | Preview creates the job; commit requires `import_job_id`. |
| import_files | `import_job_id`, `filename`, `content_sha256`, `source_hash`, `status` | Represents the supervised paste/JSON payload or future uploaded file. |
| import_rows | `raw_payload`, `raw_text`, `source_hash`, `source_message_key`, `row_classification`, `parse_confidence`, `warnings`, `rejected_reason`, `committed_entity_type`, `committed_entity_id` | Preserves row-level evidence and commit outcome. |

Preview may create `VALID`, `WARNING`, `DUPLICATE`, or `REJECTED` rows. Commit only commits `VALID` rows and records the committed entity id.

### deal_radar_results

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| listing_id | uuid | active candidate |
| window | text | 3m/6m/12m/all |
| verdict | text | insufficient/under_market_strong/under_market_weak/fair/overpriced/review |
| confidence | text | high/medium/low |
| metrics | jsonb | comps count, median, delta |
| included_sold_comp_ids | uuid[] | |
| excluded_reasons | jsonb | |
| generated_at | timestamptz | |

### conversations

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| contact_id | uuid | nullable |
| channel | text | WABA/IG/FB/EMAIL/TELEGRAM/etc |
| external_thread_id | text | nullable |
| assigned_user_id | uuid | nullable |
| status | text | open/replied/pending_review/ignored/closed |
| last_inbound_at | timestamptz | nullable |
| last_outbound_at | timestamptz | nullable |
| created_at | timestamptz | |

### messages

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| conversation_id | uuid | |
| contact_id | uuid | nullable |
| direction | text | inbound/outbound |
| channel | text | WABA/IG/etc |
| message_type | text | text/image/video/document/template/system |
| text_preview | text | bounded |
| text_body_encrypted | text | optional |
| external_message_id | text | nullable |
| delivery_status | text | received/sent/delivered/read/failed |
| actor_user_id | uuid | nullable |
| created_at | timestamptz | |

### action_items

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| branch_id | uuid | |
| contact_id | uuid | nullable |
| listing_id | uuid | nullable |
| buyer_request_id | uuid | nullable |
| assigned_user_id | uuid | required |
| action_type | text | follow_up/survey/note/status/done/reactivate/approval |
| due_at | timestamptz | nullable |
| status | text | pending/done/snoozed/nurture/suppressed/closed_lost/blocked |
| outcome | text | nullable |
| reason | text | nullable |
| source | text | system/manual/import/ai |
| created_at | timestamptz | |
| completed_at | timestamptz | nullable |

### approvals

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | |
| branch_id | uuid | nullable |
| approval_type | text | outbound_message/bulk_action/policy_change/import_apply |
| target_type | text | message/action/import/policy |
| target_id | uuid | nullable |
| status | text | pending/approved/rejected/expired |
| requested_by | uuid | nullable |
| resolved_by | uuid | nullable |
| payload | jsonb | redacted data |
| created_at | timestamptz | |
| resolved_at | timestamptz | nullable |

### audit_log

Append-only.

| Column | Type | Notes |
|---|---|---|
| id | uuid | pk |
| org_id | uuid | nullable for platform events |
| actor_user_id | uuid | nullable |
| action | text | endpoint/command/event |
| target_type | text | table/domain |
| target_id | text | |
| request_id | text | |
| before_hash | text | nullable |
| after_hash | text | nullable |
| safety_flags | jsonb | client_outbound_sent=false etc |
| metadata | jsonb | token source, IP, user agent, etc |
| created_at | timestamptz | |

## Search index fields

### listing_search_documents

- org_id
- listing_id
- canonical_area
- title
- normalized_text
- price range bucket
- specs tokens
- raw evidence hash
- status
- sold suppression flag

### request_search_documents

- org_id
- buyer_request_id
- canonical_area
- normalized_text
- budget bucket
- specs tokens
- status

## Mapping from current UIOS local files

| Current file | SaaS table |
|---|---|
| `data/raw_crm_input.csv` | contacts, leads, buyer_requests, action_items |
| `data/listings.csv` | listings, listing_versions, listing_source_events |
| `data/buyer_requests.csv` | buyer_requests |
| `data/property_sold_comps.csv` | sold_comps |
| `data/crm_actions.jsonl` | action_items, audit_log |
| `data/waba_message_events.jsonl` | source_events, conversations, messages |
| `data/meta_originated_lead_intake_staging.jsonl` | lead_staging |
| `data/waba_outbound_audit.jsonl` | messages, audit_log |
| `results/*` | reports, object_storage artifacts, audit_log |

## Data quality flags

Every import/parsing result can set flags:

- `missing_phone`
- `missing_area`
- `ambiguous_area`
- `missing_budget`
- `ambiguous_budget`
- `multi_listing_blob`
- `request_not_listing`
- `rent_not_sale`
- `stale_repost`
- `possible_duplicate`
- `sold_evidence_unverified`
- `unsupported_area`
- `source_conflict`
- `needs_operator_review`

## Data migration rule

Migration from local UIOS must be:

1. read-only scan;
2. dry-run report;
3. duplicate report;
4. staging import;
5. operator review;
6. commit with backup/audit;
7. post-migration comparison.

No direct destructive migration.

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
