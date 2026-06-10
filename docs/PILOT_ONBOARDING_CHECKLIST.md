# Pilot Onboarding Checklist

Date: 2026-05-22

## Pilot scope

Recommended first pilot:

- one branch;
- 5-15 agents;
- 45-60 days;
- supervised data import;
- receive-only WABA staging;
- manager/HQ visibility;
- no autonomous outbound.

## Client data needed

Collect these before setup:

- legal company/agency name;
- branch name and city;
- branch manager;
- active agent list;
- admin/HQ users;
- current lead sources;
- current lead status/stage language;
- existing listing spreadsheet/export;
- buyer/renter request spreadsheet/export;
- sold-comp evidence if available;
- current follow-up SLA;
- survey booking process;
- known leakage complaints.

## Users and roles

Minimum pilot roles:

- `HQ_ADMIN`: can view tenant-wide dashboards and setup.
- `BRANCH_MANAGER`: can view branch rollups, imports, approvals, workload, and leakage.
- `AGENT`: can work lead queues, tasks, matches, inbox drafts, and surveys.
- `IMPLEMENTATION_CONSULTANT`: can supervise imports and QA during onboarding.

Every user must have:

- name;
- email;
- branch assignment where applicable;
- role;
- active/inactive status.

## Lead sources

Document all sources:

- WhatsApp inbound;
- Instagram;
- Facebook/Meta lead ads;
- website forms;
- property portals;
- walk-in/offline;
- agent referrals;
- developer project campaigns.

For each source, capture:

- owner;
- data format;
- expected volume;
- duplicate identifier;
- current follow-up SLA;
- consent/source evidence.

## Listing import format

Minimum fields:

- title;
- area;
- price;
- property type;
- status;
- LT;
- LB;
- bedrooms;
- bathrooms;
- source;
- owner/agent/source contact if available;
- freshness date or freshness status.

Source evidence fields to collect when available:

- `source_message_key`;
- `source_chat`;
- `source_sender`;
- `source_timestamp`;
- `raw_post_text`;
- `import_batch_id`;
- `source_hash`;
- `source_confidence`.

Notes:

- pasted listing text is allowed for supervised preview;
- ambiguous multi-listing blobs should be split before commit;
- imports must preserve source evidence.

## Buyer request import format

Minimum fields:

- contact or buyer identifier;
- preferred area;
- budget min;
- budget max;
- property type;
- timeline;
- financing;
- request status;
- raw source text if parsed.
- request type: `BUYER`, `RENTER`, or `UNKNOWN`.

Optional:

- own-use/investment hint;
- rent/buy classification;
- bedroom/bathroom requirement;
- do-not-contact status.

Request-type rules:

- `BUYER` is used for sale purchase demand.
- `RENTER` is used for rental demand.
- `UNKNOWN` requires review before matching or must be explicitly included with `include_unknown=true`.
- Buyer search excludes renter rows by default.

## Sold comps import format

Minimum fields:

- area;
- sold price;
- property type;
- sold date if known;
- confidence/source;
- LT/LB if known.
- sold-comp fingerprint or source message key if available.

Rules:

- sold comps are evidence, not active listings;
- missing or weak sold-comp evidence lowers confidence;
- never present value checks as guaranteed valuation.

## Agent action workflow setup

Each branch should agree on daily action semantics:

- `next_action_at` is required for active leads whenever possible;
- due actions appear in the Agent Action Queue;
- `Done` means handled/reviewed and should stop repeat surfacing;
- `Snooze` hides the item temporarily;
- `Nurture` moves the item to a longer 90-day follow-up cadence;
- `Suppress` hides irrelevant/stale items;
- every visible action should include `why_am_i_seeing_this`.

Branch managers should review due actions, overdue actions, WABA reply actions, and suppressed/handled counts during weekly check-ins.

## WABA readiness

MVP behavior:

- dev ingest/receive-only;
- no live Meta API call;
- no outbound send endpoint;
- drafts require human approval;
- approval does not send.
- deterministic lead summary extracts area, budget, financing, timeline, property type, and missing questions where possible;
- deterministic Indonesian draft replies are generated without a live LLM;
- every draft remains draft/approval state only.

Future WABA requirements before live send:

- verified WABA account;
- tenant-specific credentials stored outside repo;
- template policy;
- do-not-contact handling;
- approval-aware manual send module;
- audit of every send attempt.

## No-scraping policy

Forbidden:

- WhatsApp Web scraping;
- unofficial WhatsApp database/API access;
- hidden reply automation;
- clear-chat automation;
- contact-client automation.

Allowed:

- supervised export/import;
- JSON/text paste preview;
- official WABA inbound webhook in future enterprise mode.

## Consent and data policy

Before pilot:

- confirm lawful basis for storing customer contact data;
- confirm source evidence for imported leads;
- mark do-not-contact contacts;
- restrict tenant data by organization and branch;
- avoid importing private chat content beyond the pilot purpose;
- keep secrets outside repo.

## Data quality checklist

Track these during onboarding and weekly pilot review:

- unknown area rate;
- missing price count;
- duplicate `source_message_key` count;
- missing request type count;
- missing `next_action_at` count;
- import warning rows;
- import rejected rows;
- sold comps missing fingerprint/source evidence.

## Client responsibilities

Before the pilot starts, client must nominate:

- implementation owner;
- branch manager;
- user list with roles and branch assignment;
- sample active listings;
- sample buyer/renter requests;
- sold-comp evidence samples if available;
- consent/source evidence for imported data;
- agreement that the pilot uses supervised imports and no scraping.

## Success metrics setup

Agree on baseline:

- current lead volume;
- current overdue follow-ups;
- current untriaged WABA messages;
- current survey queue accuracy;
- current buyer-listing match process;
- current manager visibility.

Agree on weekly review cadence with branch manager and implementation consultant.
