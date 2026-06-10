# Paid Pilot Gate Evidence

Date: 2026-05-31

Status: Evidence tracker. Current paid-pilot gate remains blocked.

## Evidence Items

| Evidence | Current status | Template / source |
|---|---|---|
| Staging target chosen | MISSING | `docs/STAGING_DEPLOYMENT_DRILL_REPORT.md` |
| Staging deployment run | MISSING | `results/staging_deployment_drill/` |
| Staging migration run | MISSING | `results/staging_deployment_drill/` |
| Staging backup/restore | MISSING | `results/staging_deployment_drill/` |
| Monitoring alert drill | LOCAL_DRILL_ONLY | `results/monitoring_alert_drill/latest.json`; external alert evidence still missing |
| Primary support owner | MISSING | `docs/PAID_PILOT_SUPPORT_ASSIGNMENT_TEMPLATE.md` |
| Backup support owner | MISSING | `docs/PAID_PILOT_SUPPORT_ASSIGNMENT_TEMPLATE.md` |
| Client onboarding sign-off | MISSING | `docs/PILOT_ONBOARDING_CHECKLIST.md` |
| DPA/data policy approval | MISSING | `docs/PAID_PILOT_DPA_DATA_POLICY_TEMPLATE.md` |
| Billing/payment operating plan | TEMPLATE_ONLY | `docs/BILLING_PAYMENT_OPERATIONS_PLAN.md` |
| MFA/SSO waiver or implementation | MFA_FOUNDATION_AND_RECOVERY_DRILL_LOCAL | `docs/AUTH_MFA_TOTP_FOUNDATION.md`, `docs/AUTH_MFA_ROLLOUT_POLICY.md`, `docs/AUTH_MFA_RECOVERY_OPERATIONS_DRILL.md`, and `results/auth/mfa_recovery_drill/latest.json`; paid pilot still needs rollout approval, SSO decision/waiver, named recovery owner, and external security review. |
| Auth email delivery | AUTH_EMAIL_OUTBOX_LOCAL | `docs/AUTH_EMAIL_DELIVERY_FOUNDATION.md`; `auth_email_delivery_events` records reset/invite delivery attempts with redacted previews and no live provider. Paid pilot still needs provider configuration or written waiver plus staging delivery evidence. |
| External security review | MISSING | `docs/EXTERNAL_SECURITY_REVIEW_CHECKLIST.md` |

## Current Gate Verdict

`BLOCKED_FOR_PAID_BRANCH_PILOT`

## Rule

This tracker can reference external signed artifacts, but real client-sensitive contracts, IDs, tokens, payment evidence, and private reports should not be committed to this repo.
