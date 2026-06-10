# 08 — Security, Privacy, Compliance, and Trust Plan

Date: 2026-05-21

## Security objective

To sell UIOS Property Command Center to Xavier Marks/Brighton-level companies, the system must be trusted with:

- customer phone numbers;
- WhatsApp conversations;
- lead intent and budget;
- property-owner data;
- agent performance;
- sales pipeline;
- sold-comp evidence;
- WABA credentials;
- branch/HQ business metrics.

Security must therefore be part of the product, not an afterthought.

## Trust principles

1. Data belongs to the customer organization.
2. Every tenant is isolated.
3. Every write is attributable.
4. Every outbound message is auditable.
5. Secrets are never stored in reports or logs.
6. AI does not silently send or mutate truth.
7. Admin/support access is logged and minimized.
8. Imports preserve source lineage and operator consent.
9. Deletions and restores require confirmation and audit.

## Data classification

| Class | Examples | Handling |
|---|---|---|
| Public | public listing description, published property photos | normal storage |
| Internal | branch reports, agent leaderboard | tenant-only |
| Confidential | phone numbers, buyer budgets, conversations | encrypted/limited access |
| Restricted | WABA token, Meta token, auth secrets | secrets manager only |
| Audit | action logs, send attempts, import hashes | append-only/tamper-evident |

## Privacy requirements

### P0 requirements

- normalize and optionally hash phone identity;
- limit raw conversation access by role;
- provide data export per tenant;
- provide deletion/anonymization workflow;
- do-not-contact enforcement;
- opt-out handling for broadcasts/templates;
- data retention configuration;
- privacy policy and DPA for enterprise.

### P1 requirements

- field-level masking for analysts;
- phone/email masking for branch roles where needed;
- support data minimization on import;
- retention window for raw import artifacts;
- privacy impact assessment template.

## Tenant isolation

All application queries must include `org_id`. Branch-level users also require branch scoping unless role grants broader access.

Test categories:

- agent cannot view other branch's leads;
- branch manager cannot view other org;
- support admin cannot access customer data without support session audit;
- API tokens cannot cross tenants;
- webhook phone number id resolves to exactly one tenant.

## Authentication

MVP:

- email/passwordless or secure password + MFA;
- session cookies;
- CSRF protection;
- role-based permissions.

Enterprise:

- SSO/SAML/OIDC;
- MFA enforcement;
- IP allowlist optional;
- audit login events;
- session timeout;
- device/session management.

## Authorization

Role checks for every endpoint.

Examples:

- Agent can manage assigned leads.
- Agent can search listings if branch policy allows.
- Agent cannot change WABA templates.
- Branch manager can reassign branch leads.
- HQ can view branch analytics.
- Admin/VA can import but not send messages unless allowed.
- Platform support cannot send customer messages.

## Secrets management

Secrets include:

- WABA access token;
- WABA app secret;
- Meta access token;
- Telegram bot token if used;
- database credentials;
- AI provider keys;
- encryption keys.

Rules:

- no secrets in `.env` committed to repo;
- no secrets in logs;
- no secrets in audit payload;
- no secrets in dashboard JSON;
- rotate secrets on employee/client offboarding;
- use cloud secrets manager in production.

## Audit logging

Every write should log:

- actor user;
- role;
- org/branch;
- action;
- target;
- before/after hash or bounded diff;
- timestamp;
- IP/user agent;
- safety flags;
- outbound flags;
- approval id if relevant.

Send audit must include:

- message id;
- contact id;
- channel;
- template/draft id;
- operator id;
- policy checks;
- do-not-contact result;
- WABA response status;
- redacted message preview;
- no token/raw payload.

## AI safety

AI outputs are riskier than deterministic parsing.

Required AI safeguards:

- no autonomous send;
- no autonomous CRM truth mutation;
- quote/source evidence where possible;
- mark missing facts;
- ask review question instead of guessing;
- refuse if do-not-contact or policy blocked;
- store prompt version and context ids;
- evaluate with human feedback.

## WABA compliance

- use official WhatsApp Business Platform;
- honor 24-hour customer service window;
- use approved templates outside the window;
- provide opt-out where appropriate;
- prevent mass blasting without policy and segmentation;
- audit all send attempts;
- block sends to do-not-contact contacts;
- separate webhook receive from send path.

## Import compliance

For supervised WhatsApp/Telegram export backfill:

- require customer/operator ownership/permission;
- store source hash;
- preserve no-delete/no-clear-chat/no-outbound boundaries;
- classify as backfill, not live automation;
- provide deletion/anonymization request workflow;
- avoid importing irrelevant private content when possible.

## Backup and retention

Default retention proposal:

| Data | Retention |
|---|---|
| Active CRM/contact | while customer account active |
| Raw import artifacts | 90–365 days configurable |
| Conversation previews | configurable, default 365 days |
| Audit logs | 2–7 years depending contract |
| WABA send audit | 2–7 years depending contract |
| Deleted contact tombstone | minimal hash only, configurable |

## Incident response

Severity examples:

### SEV1

- cross-tenant data exposure;
- unauthorized outbound messages;
- leaked WABA token;
- database breach.

### SEV2

- WABA webhook outage;
- wrong branch assignment at scale;
- dashboard shows stale dangerous state;
- import writes wrong records.

### SEV3

- slow search;
- report generation failure;
- minor UI defect.

Incident workflow:

1. detect;
2. stop unsafe path;
3. preserve logs;
4. notify internal owner;
5. assess affected tenants;
6. fix/rollback;
7. customer notification if needed;
8. postmortem;
9. update tests/guardrails.

## Enterprise trust roadmap

### Minimum for paid pilot

- role-based access;
- encrypted secrets;
- audit logs;
- backups;
- no autonomous send;
- support SOP;
- privacy policy draft.

### Minimum for large agency

- DPA;
- data retention config;
- incident response SOP;
- tenant export;
- support access audit;
- staging/production separation;
- WABA setup runbook.

### Long term

- ISO 27001 preparation;
- penetration testing;
- SOC2-like controls;
- SSO;
- advanced access reviews.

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
