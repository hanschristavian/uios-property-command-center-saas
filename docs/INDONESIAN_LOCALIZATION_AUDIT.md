# Indonesian Localization Audit

Date: 2026-06-01

Scope: Slice 11.6 localizes user-facing SaaS web copy and friendly-pilot packet docs for an Indonesian property branch audience. Technical identifiers, route paths, API field names, DB columns, env variables, and internal code symbols remain English by design.

## Surface Audit

| Surface | Current language | Should be | Status | Notes |
|---|---|---|---|---|
| `/dashboard` | Mixed English/Indonesian | Indonesian with accepted product terms | LOCALIZED | Agent cockpit, leakage rows, metrics, and action queue copy localized. Terms like lead, WABA, draft, approval remain intentional. |
| `/imports` | Mixed English/Indonesian | Indonesian with accepted product terms | LOCALIZED | Supervised import workflow and table labels localized. `source_type` remains API field key only. |
| `/listings` | Mixed English/Indonesian | Indonesian with accepted product terms | LOCALIZED | Listing list/detail and source evidence copy localized. Technical labels like LT/LB and freshness remain intentional. |
| `/buyer-requests` | Mixed English/Indonesian | Indonesian with accepted product terms | LOCALIZED | Buyer/renter request detail, evidence, and matching call-to-action localized. `BUYER`, `RENTER`, `UNKNOWN` remain status values. |
| `/matches` | English | Indonesian with accepted product terms | LOCALIZED | Page description, explanation panel, and empty state localized. Score/confidence remain product metrics. |
| `/deal-radar` | Mostly Indonesian | Indonesian with accepted product terms | LOCALIZED | Disclaimer and deal sections already Indonesian; table terms kept concise for demo readability. |
| `/waba-inbox` | English | Indonesian with accepted product terms | LOCALIZED | Receive-only safety copy and workflow panel localized. WABA, draft, approval, and conversation remain intentional terms. |
| `/approvals` | Mostly Indonesian | Indonesian with accepted product terms | LOCALIZED | Approval detail and decision controls localized; approval remains no-send. |
| `/manager` | English | Indonesian with accepted product terms | LOCALIZED | Branch manager leakage, workload, and action summary copy localized. |
| `/hq` | Mostly Indonesian | Indonesian with accepted product terms | LOCALIZED | HQ rollup copy localized; enterprise/HQ terms remain intentional. |
| `/branch-admin` | Mostly Indonesian | Indonesian with accepted product terms | LOCALIZED | Branch admin overview localized. |
| `/branch-admin/users` | English | Indonesian with accepted product terms | LOCALIZED | User/seat policy copy localized. Role values remain internal enum values. |
| `/branch-admin/invites` | English | Indonesian with accepted product terms | LOCALIZED | Manual-copy invite wording localized. Tokens still displayed once only. |
| `/branch-admin/subscription` | English | Indonesian with accepted product terms | LOCALIZED | Seat/subscription labels localized. |
| `/branch-admin/waba` | English | Indonesian with accepted product terms | LOCALIZED | WABA receive-only configuration safety copy localized. |
| `/branch-admin/routing` | English | Indonesian with accepted product terms | LOCALIZED | Routing description and eligible-agent labels localized. |
| `/branch-admin/sessions` | English | Indonesian with accepted product terms | LOCALIZED | Session control copy localized. |
| `/branch-admin/auth-email-events` | English | Indonesian with accepted product terms | LOCALIZED | Auth email event review copy localized; live email still disabled. |
| `/super-admin` | English | Indonesian with accepted product terms | LOCALIZED | Control-plane dashboard copy localized. Super Admin and KAIROS remain product/admin terms. |
| `/super-admin/organizations` | English | Indonesian with accepted product terms | LOCALIZED | Tenant registry description and table labels localized. |
| `/super-admin/subscriptions` | English | Indonesian with accepted product terms | LOCALIZED | Subscription control-plane copy localized. |
| `/super-admin/usage` | English | Indonesian with accepted product terms | LOCALIZED | Platform usage metrics localized. |
| `/login` | Mostly Indonesian | Indonesian with accepted product terms | LOCALIZED | Login, MFA, and recovery copy localized; auth/security terms kept where clearer. |
| `/logout` | Indonesian | Indonesian | LOCALIZED | Session revoke copy localized. |
| `/account/session` | English | Indonesian with accepted product terms | LOCALIZED | Session detail labels localized. |
| `/account/security` | English | Indonesian with accepted product terms | LOCALIZED | Security control descriptions localized. |
| `/accept-invite` | Indonesian | Indonesian | LOCALIZED | Manual-copy invite acceptance localized. |
| `docs/pilot_packet/01_ONE_PAGE_PITCH.md` | English | Indonesian | LOCALIZED | Rewritten as Indonesian client-facing one-pager. |
| `docs/pilot_packet/02_DEMO_WALKTHROUGH.md` | English | Indonesian | LOCALIZED | Rewritten as Indonesian demo walkthrough. |
| `docs/pilot_packet/03_FRIENDLY_PILOT_SCOPE.md` | English | Indonesian | LOCALIZED | Rewritten as Indonesian friendly pilot scope. |
| `docs/pilot_packet/04_DATA_REQUEST_TEMPLATE.md` | English | Indonesian | LOCALIZED | Rewritten as Indonesian data request template. |
| `docs/pilot_packet/05_SAFETY_AND_COMPLIANCE_SUMMARY.md` | English | Indonesian | LOCALIZED | Rewritten as Indonesian safety/compliance summary. |
| `docs/pilot_packet/06_PRICING_OPTIONS_FOR_FIRST_PILOT.md` | English | Indonesian | LOCALIZED | Rewritten as Indonesian pricing options. |
| `docs/pilot_packet/07_DEMO_FEEDBACK_FORM.md` | English | Indonesian | LOCALIZED | Rewritten as Indonesian feedback form. |
| `docs/FRIENDLY_PILOT_NEXT_STEPS.md` | English | Indonesian | LOCALIZED | Rewritten as Indonesian next-steps guide. |
| Deterministic WABA draft copy | Indonesian | Natural Indonesian | VERIFIED | `suggest_waba_reply` already generates Indonesian draft-only messages and does not call live LLM. |

## Intentional English / Technical Terms

These terms remain visible where they are clearer for operators or map to existing product/API concepts:

- UIOS, KAIROS, WABA, API, MVP, CRM, CSV, JSON, CSRF, MFA, TOTP, OTP, SSO, LLM;
- lead, listing, buyer, renter, draft, approval, pipeline, dashboard, workflow, import, source, score, confidence, freshness;
- tenant, branch, owner, role, seat, subscription, support, staging, production, local;
- route paths such as `/dashboard`, `/waba-inbox`, and `/branch-admin/*`;
- enum/status values such as `BUYER`, `RENTER`, `UNKNOWN`, `WAITING_APPROVAL`, and `DRAFT`;
- DB/API field names such as `source_message_key`, `raw_post_text`, and `next_action_at`.

## Verification Method

`scripts/localization_check.py` scans the user-facing web and pilot-doc surfaces and writes:

- `results/localization/latest.json`
- `results/localization/latest.md`

The check fails on known English headings and UI phrases that should have been localized. It allows warnings for technical/product terms and does not scan code identifiers, backend APIs, developer docs, or route names as localization failures.
