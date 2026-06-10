# 06 — API, Integrations, and WABA Specification

Date: 2026-05-21

## MVP WABA Policy Addendum

This repo implements WABA as a receive-only inbox shell for the first MVP. The accepted path is:

1. Dev ingest stores an inbound event.
2. The event appears in a conversation.
3. An operator creates a draft reply.
4. The draft is submitted for approval.
5. A manager approves or rejects.
6. No message is sent by this MVP.

Forbidden in MVP:

- WABA send endpoint.
- Meta Graph send call.
- Autonomous reply.
- WhatsApp Web scraping.
- Unofficial/private WhatsApp database or API access.
- Browser automation to contact clients.
- Clear-chat automation.

Future send behavior, if explicitly approved in a later slice, must be:

- manually triggered;
- approval-aware;
- tenant-config gated;
- audited before and after the attempt;
- blocked by do-not-contact;
- blocked when WABA credentials are missing;
- blocked when template/window policy requires an approved template and none exists;
- never triggered by AI alone.

Every MVP WABA response payload must keep `outbound_sent=false`.

## Integration philosophy

Enterprise UIOS should use official APIs for live intake and supervised imports for backfill. It should avoid scraping, unofficial WhatsApp APIs, or hidden browser automation for sending.

## Integration map

| Source | Use | MVP method | Scale method |
|---|---|---|---|
| WhatsApp Business Platform | primary lead/conversation intake | WABA webhook receive/stage | WABA + templates + manual send |
| Instagram DM/comments | social lead intake | disabled/dry-run webhook | Meta Graph webhook/API |
| Facebook Lead Ads | lead import/source attribution | CSV import | Meta Graph API |
| Click-to-WhatsApp Ads | ad-source linked WABA leads | UTM/ad payload if available | WABA + Meta Ads join |
| Website forms | direct agency site lead | form API | full source adapter |
| Property portal | lead/listing import | CSV/manual | API/partner integration |
| WhatsApp group export | listing/request backfill | supervised export import | only backfill/QA, not stealth live automation |
| Telegram export | listing/request backfill | supervised export import | only backfill/QA |
| Google Sheets | developer/KPR/project data | snapshot sync | optional connector |

## WABA architecture

### Inbound webhook flow

```text
Meta WABA webhook
  → verify signature
  → resolve tenant by phone_number_id
  → persist source event
  → create/update conversation
  → stage lead/contact facts
  → notify assigned user/manager
  → refresh inbox/read model
  → stop
```

No outbound send from webhook handler.

### Manual send flow

```text
operator opens conversation
  → UI shows suggested draft
  → operator edits/approves
  → policy check
  → WABA window/template check
  → do_not_contact check
  → send request
  → audit attempt
  → update message status
  → refresh conversation
```

### Policy checks

Before every send:

- tenant send enabled;
- user has role permission;
- dashboard/session/action token valid;
- contact not do-not-contact;
- WABA phone number configured;
- access token present in secrets manager;
- recipient normalized;
- message content not empty unless media allowed;
- 24-hour window or approved template available;
- rate limit not exceeded;
- audit log writable.

### WABA template handling

Tables:

- `waba_templates`
- `waba_template_versions`
- `waba_template_usage`

Fields:

- org_id;
- name;
- language;
- category;
- status;
- body;
- variables;
- approved_at;
- last_used_at.

Template use cases:

- first contact after lead form;
- follow-up outside 24h window;
- survey reminder;
- document reminder;
- viewing confirmation;
- post-survey check-in;
- reactivation.

No mass broadcast without explicit approval and segmentation.

## API endpoints

### Auth / org

```http
GET /api/me
GET /api/orgs/current
GET /api/branches
POST /api/users/invite
PATCH /api/users/{id}/role
```

### Lead intake

```http
POST /api/leads/stage
GET /api/leads/staging
POST /api/leads/{staging_id}/commit
POST /api/leads/{staging_id}/reject
GET /api/leads/{id}
PATCH /api/leads/{id}
```

### Conversations / WABA

```http
POST /webhooks/waba
GET /api/conversations
GET /api/conversations/{id}
POST /api/conversations/{id}/draft-reply
POST /api/conversations/{id}/manual-send
POST /api/conversations/{id}/manual-send-media
POST /api/conversations/{id}/mark-done
```

### Listings

```http
GET /api/listings
POST /api/listings
GET /api/listings/{id}
PATCH /api/listings/{id}
POST /api/listings/import/preview
POST /api/listings/import/apply
POST /api/listings/{id}/status
GET /api/listings/search
GET /api/listings/{id}/versions
```

### Buyer requests

```http
GET /api/buyer-requests
POST /api/buyer-requests
GET /api/buyer-requests/{id}
PATCH /api/buyer-requests/{id}
GET /api/buyer-requests/search
```

### Matching

```http
POST /api/matches/generate
GET /api/matches/{id}
POST /api/matches/{id}/recommendation-draft
POST /api/matches/{id}/mark-sent
```

### Actions

```http
GET /api/actions/today
POST /api/actions
POST /api/actions/{id}/done
POST /api/actions/{id}/snooze
POST /api/actions/{id}/nurture
POST /api/actions/{id}/suppress
```

### Sold comps / deal radar

```http
POST /api/sold-comps/preview
POST /api/sold-comps
GET /api/sold-comps/search
POST /api/deal-radar/run
GET /api/deal-radar/latest
```

### Dashboards

```http
GET /api/dashboard/agent-today
GET /api/dashboard/branch-manager
GET /api/dashboard/hq
GET /api/dashboard/data-quality
GET /api/dashboard/system-health
```

### Meta Ads

```http
POST /api/meta-ads/import/preview
POST /api/meta-ads/import/apply
GET /api/meta-ads/quality-report
```

## Webhook safety

All webhook handlers must return quickly after persistence and queueing. Processing should be asynchronous.

Required fields in stored webhook events:

- tenant/org resolution;
- raw payload hash;
- external event id;
- received_at;
- signature verification result;
- processing status;
- error details if failed;
- safety flags.

## Import safety

All imports follow the same pattern:

```text
upload/drop source
  → hash source
  → preview parse
  → show counts/errors/duplicates
  → operator apply
  → backup affected data/read model
  → write staged/production rows
  → audit
  → refresh dashboard
```

## API authentication

Recommended:

- user login via email/OTP or passwordless;
- optional SSO for enterprise;
- session or JWT;
- CSRF protection for browser writes;
- API keys only for server-to-server integrations;
- audit every admin and write endpoint.

## Rate limits

Apply per org:

- inbound webhook high but controlled;
- manual send protected by WABA limits;
- AI drafts quota;
- import file size limit;
- search query limit;
- report generation cooldown.

## Integration risks

1. WABA template approvals can delay rollout.
2. Meta webhook payloads vary and must be normalized conservatively.
3. Property portals may not expose clean API access.
4. WhatsApp group export backfill may contain personal data; require explicit customer data ownership and consent policy.
5. API rate limits and Meta changes require monitoring.
6. AI auto-reply from competitors can be faster, but UIOS should be safer and more property-aware.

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
