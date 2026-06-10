# 11 — Testing, QA, and Acceptance Criteria

Date: 2026-05-21

## Test philosophy

UIOS Property Command Center is high-risk because it touches real leads, phone numbers, WhatsApp, and property sales. Testing must protect against:

- unauthorized outbound messages;
- tenant leakage;
- data corruption;
- stale dashboards;
- wrong duplicate handling;
- unsafe imports;
- AI hallucination;
- sold-comps misuse;
- WABA policy violations.

## Test layers

### Unit tests

Cover:

- budget parser;
- area normalizer;
- phone normalizer;
- listing parser;
- request parser;
- sold-comp evaluator;
- match scoring;
- action status logic;
- request-type filtering;
- source-evidence serialization;
- policy checks.

### Integration tests

Cover:

- WABA inbound event → staging;
- manual send policy check;
- import preview/apply;
- lead staging commit;
- listing search;
- buyer request search;
- match generation;
- dashboard refresh;
- audit log write;
- backup/restore.

### End-to-end tests

Branch pilot flows:

1. Lead arrives from WABA.
2. Lead is staged.
3. Duplicate check passes.
4. Agent sees conversation.
5. Draft is generated.
6. Operator sends manually or copies.
7. Next action is scheduled.
8. Buyer request is matched to listings.
9. Survey is scheduled.
10. Manager sees action completed.

### Safety regression tests

Must always pass:

- webhook never sends;
- AI draft never sends;
- no send without role;
- no send to do-not-contact;
- no send outside policy window without template;
- no secret in logs;
- no token in dashboard JSON;
- approval queue cannot be bypassed;
- tenant A cannot read tenant B;
- sold comps do not become active listings.
- listing/request/sold-comp source evidence persists on detail endpoints;
- list endpoints do not dump raw source text;
- renter requests do not match sale-only listings by default;
- agent action queue controls never send client messages.

## Core acceptance checks for Codex slices

Every slice should run at least:

```bash
python3 scripts/boot_check.py
python3 scripts/runtime_health_check.py --strict
python3 scripts/telegram_readiness_check.py
python3 -m unittest discover -s tests -p 'test_*.py'
```

If full test suite is too slow, run focused tests plus document why full suite was not run.

## Property parser tests

### Budget examples

Must parse:

- `900jt`
- `900 juta`
- `1,5M`
- `1.5M`
- `1.5B`
- `800-1.5M`
- `800jt-1,5M`
- `Budget max 5.5M`

Must not confuse:

- LT/LB values as budget;
- phone numbers as budget;
- URLs as budget;
- m2 as price.

### Listing examples

Must classify:

- sale listing;
- rent listing;
- buyer request;
- renter request;
- sold listing evidence;
- multi-listing blob requiring review.

### Area examples

Must handle:

- canonical area;
- aliases;
- nearby/fallback only when configured;
- no synthetic directional area guesses;
- footer/source-chat noise ignored.

## WABA tests

### Inbound

- valid webhook signature accepted;
- invalid signature rejected;
- tenant resolved by phone number id;
- event stored;
- conversation staged;
- no send occurs.

### Manual send

- missing token blocks;
- invalid role blocks;
- do-not-contact blocks;
- policy disabled blocks;
- missing WABA token blocks;
- outside 24h window without template blocks;
- valid manual send audits.

## Dashboard tests

- locked dashboard cannot write;
- unlocked dashboard with valid token can perform allowed local writes;
- token in query string rejected;
- token value never shown;
- action confirmation modal appears;
- mobile layout has no horizontal overflow;
- stale action data is hidden or flagged;
- dashboard freshness timestamp visible.

## Multi-tenant tests

- every table requires org_id;
- every query scopes by org_id;
- agent cannot see other branch unless permission;
- webhook cannot attach event to wrong org;
- API keys scoped to org;
- support admin access audited.

## Import tests

- preview does not mutate;
- apply requires explicit confirmation;
- backup created before mutation;
- audit written after mutation;
- duplicate source message not imported twice;
- sold evidence routes to sold comps, not active listings;
- import rows preserve `source_message_key`, raw text, source hash, row classification, parse confidence, warnings, rejected reason, and committed entity id;
- request imports preserve `BUYER`, `RENTER`, or `UNKNOWN`;
- failed imports do not mark success;
- no raw export deletion.

## AI tests

- missing facts remain missing;
- draft includes review required flag;
- do-not-contact blocks draft-to-send path;
- no direct send action from model output;
- model output is bounded length;
- prompt context ids logged;
- hallucinated listing ids rejected.

## Performance tests

Pilot thresholds:

- dashboard load < 3s after read model exists;
- listing search < 2s typical, < 5s broad query;
- match generation < 5s for one buyer;
- import preview accepts large files asynchronously;
- WABA webhook response < 1s after persistence.

Enterprise thresholds need dedicated load tests.

## Launch gates

### Pilot launch gate

- all P0 safety tests pass;
- WABA send path manual-only;
- import preview/apply audited;
- manager dashboard accurate on test data;
- backup/restore tested;
- support runbook written;
- no guaranteed sales claims in client docs.

### Enterprise launch gate

- tenant isolation tests;
- SSO/MFA where contracted;
- data retention configured;
- incident response tested;
- WABA templates approved;
- monitoring alerts active;
- database backup restore tested;
- support access audit enabled.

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
