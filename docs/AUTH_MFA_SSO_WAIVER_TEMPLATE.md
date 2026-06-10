# Auth MFA / SSO Waiver Template

Date: 2026-05-31

Status: Template only. Not approved.

## Purpose

Slice 13 and 13.5 provide email/password auth, Argon2id password hashing, HttpOnly sessions, CSRF, single-session enforcement, RBAC, login/reset rate limits, password reset, and invite flows.

Slice 17 provides authenticator-app TOTP MFA foundation. SSO is still not implemented, and MFA rollout/recovery policy is not yet approved for a named paid pilot.

This template records whether a friendly or paid pilot explicitly accepts that risk.

## Current Auth Controls

- Email/password login.
- Argon2id password hashes.
- Server-side session table.
- HttpOnly `uios_session` cookie.
- CSRF token for unsafe cookie-auth requests.
- Single-active-session policy.
- Disabled/locked user enforcement.
- DB-backed login/reset rate limiting.
- Password reset and invite tokens stored hashed.
- Manual-copy reset/invite tokens only until email delivery is configured.
- Authenticator-app TOTP MFA setup/login challenge.
- Hashed single-use MFA recovery codes.

## Missing Auth Controls

- Approved MFA rollout policy and recovery support process.
- SMS/email OTP if required by client policy.
- SSO/SAML/OIDC.
- Unknown-device approval.
- Production email delivery.
- External security review.
- Production rate-limit tuning from live traffic.

## Waiver Options

| Option | Meaning | Paid-pilot acceptability |
|---|---|---|
| No waiver | MFA rollout and SSO decision must be complete first | Strongest posture |
| Friendly-pilot waiver | Branch accepts local TOTP foundation without full SSO/policy for supervised demo/pilot | Acceptable for friendly pilot |
| Paid-pilot limited waiver | Client accepts local TOTP foundation without SSO for a fixed paid pilot duration | Requires written approval |
| Admin-only MFA requirement | MFA required for admins/managers before paid pilot | Recommended next hardening step |

## Approval

This waiver is valid only when client-specific fields are complete.

| Field | Value |
|---|---|
| Client | TBD |
| Pilot branch | TBD |
| Waiver option | TBD |
| Expiry date | TBD |
| Approved by client | TBD |
| Approved by UIOS | TBD |

## Gate Rule

Paid pilot remains blocked unless MFA rollout/recovery policy and SSO decision are explicitly signed/approved.
