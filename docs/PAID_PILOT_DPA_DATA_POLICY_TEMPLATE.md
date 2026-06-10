# Paid Pilot DPA / Data Policy Template

Date: 2026-05-31

Status: Template only. Not client-approved.

## Purpose

This document is the starting point for a client-specific data processing agreement and pilot data policy for UIOS Property Command Center SaaS.

It is not legal advice and does not replace counsel review.

## Parties

| Field | Value |
|---|---|
| Client legal entity | TBD |
| UIOS implementation/operator entity | TBD |
| Pilot branch | TBD |
| Client data owner | TBD |
| UIOS support owner | TBD |
| Effective date | TBD |
| Pilot duration | TBD |

## Data Categories

Expected pilot data:

- branch users, roles, and email addresses;
- property leads and contacts;
- buyer/renter requests;
- listings;
- sold-comps evidence;
- supervised WABA/inbound message examples;
- source evidence fields such as `source_message_key`, `source_chat`, `source_sender`, `source_timestamp`, `raw_post_text`, `import_batch_id`, and `source_hash`;
- audit logs, approval events, action events, and import QA rows.

Do not import:

- unrelated customer conversations;
- personal WhatsApp database dumps;
- hidden scraped WhatsApp Web content;
- secrets, tokens, API keys, or credentials;
- data for branches not in pilot scope unless explicitly approved.

## Processing Purpose

UIOS processes pilot data only to:

- organize property sales operations;
- run supervised imports/backfills;
- match buyer/renter requests to listings;
- show source evidence and data quality warnings;
- generate deterministic draft/review suggestions;
- manage approvals and audit logs;
- provide branch/HQ analytics.

UIOS does not autonomously send client messages.

## Safety Boundaries

- WABA is receive-only/dev-ingest unless a separate written scope changes it.
- No WABA send endpoint is enabled.
- No Meta API call is enabled.
- No live LLM call is enabled.
- No WhatsApp scraping or personal WhatsApp QR automation is allowed.
- Approval changes draft state only; it does not send a message.
- Sold-comps output is decision support only and not a guaranteed valuation.

## Access Control

Minimum required access model:

- named client admin;
- named branch manager;
- named implementation owner;
- named support backup before paid pilot;
- least-privilege user roles;
- support access reason required;
- audit events retained for security review.

## Retention

Pilot retention policy:

| Data type | Retention | Notes |
|---|---|---|
| Lead/contact/listing/request data | TBD | Define before paid pilot |
| Raw source text | TBD | May contain sensitive personal data |
| Audit logs | TBD | Needed for incident investigation |
| Backups | TBD | Must match backup/restore policy |
| Demo seed data | Until reset | Demo-only; not customer data |

## Deletion / Export

Before paid pilot, define:

- export format;
- deletion request contact;
- deletion SLA;
- backup deletion handling;
- audit-log retention exception, if any.

## Breach / Incident Notice

Incident contact:

- Client primary: TBD
- UIOS primary: TBD
- UIOS backup: TBD

Response targets should match `docs/SUPPORT_AND_ESCALATION_PLAN.md`.

## Approval

This template does not satisfy the paid-pilot gate until signed/approved client-specific evidence exists.

| Approver | Role | Status | Date |
|---|---|---|---|
| TBD | Client data owner | PENDING | TBD |
| TBD | UIOS operator | PENDING | TBD |

