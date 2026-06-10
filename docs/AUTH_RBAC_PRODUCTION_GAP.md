# Auth and RBAC Production Gap

Date: 2026-05-31

Current status: Slice 13 closes the production-auth foundation gap for friendly-pilot hardening. Slice 17 adds TOTP MFA foundation. Slice 18 adds auth email delivery event tracking, but no live email provider. Paid branch pilot still requires staging proof, support ownership, DPA/data policy, billing/payment operations, SSO/email decisions, and external security review.

Design record: `docs/AUTH_RBAC_PRODUCTION_DESIGN.md`.

## Completed in Slice 13

- Email/password login: `POST /auth/login`.
- Argon2id password hashing via `argon2-cffi`.
- HttpOnly cookie session: `uios_session`.
- Server-side `user_sessions` validation.
- Session expiry enforcement.
- Session revocation enforcement.
- Single-active-session-per-user policy.
- Logout endpoint: `POST /auth/logout`.
- Session inspection endpoint: `GET /auth/session`.
- CSRF token endpoint: `GET /auth/csrf`.
- Unsafe cookie-auth methods require `X-CSRF-Token`.
- Dev password helper: `POST /auth/dev-create-user-password`, local/dev/test only.
- Password change endpoint: `POST /auth/change-password`.
- User auth fields: password hash, password timestamp, failed login count, lock field, auth status, last login.
- Session fields: hashed CSRF token, expiry, auth method, session version.
- Password reset token table exists for future non-email implementation.
- Branch-admin routes use authenticated session context or local/dev headers.
- Super-admin routes use authenticated platform session or local/dev platform header.
- Production mode rejects dev-header-only protected control-plane access.
- Branch manager force logout remains same-branch scoped.
- Login success/failure and session revocation are written to `login_events`.
- Auth/session writes are audited or event-logged.

## Completed in Slice 13.5

- DB-backed auth abuse table: `auth_rate_limit_events`.
- Login failed-attempt cooldown.
- Account lock field is updated after repeated failures.
- Password reset request limits by email/IP window.
- Password reset request/confirm endpoints.
- Reset tokens stored only as hashes.
- Reset confirmation revokes active sessions.
- User invite table: `user_invites`.
- Branch-admin invite/list/revoke endpoints.
- Public accept-invite endpoint.
- Agent invite checks seat availability before token creation.
- Agent invite acceptance assigns active seat if capacity remains.
- Session cleanup script with dry-run default and `--apply` mode.
- Manual-copy token warning in frontend recovery/invite UI.

## Completed in Slice 17

- TOTP MFA user fields: `mfa_status`, `mfa_required`, `mfa_totp_secret`, `mfa_enabled_at`, `mfa_last_verified_at`.
- MFA recovery-code table: `auth_mfa_recovery_codes`.
- MFA setup endpoints:
  - `GET /auth/mfa/status`
  - `POST /auth/mfa/setup/start`
  - `POST /auth/mfa/setup/confirm`
  - `POST /auth/mfa/disable`
- MFA login challenge endpoint: `POST /auth/mfa/verify-login`.
- Password login now defers session issuance when MFA is enabled.
- Recovery codes are stored only as hashes and are single-use.
- `/login` supports MFA challenge verification.
- `/account/security` supports MFA setup/disable and displays recovery codes once.
- Focused MFA tests cover setup, challenge login, TOTP verification, recovery-code single use, and disable.

## Completed in Slice 18

- Auth email delivery event table: `auth_email_delivery_events`.
- Password reset requests create delivery events with redacted reset-link previews.
- Branch-admin invites create delivery events with redacted invite-link previews.
- Branch-admin delivery event list endpoint: `GET /branch-admin/auth-email-events`.
- Frontend event view: `/branch-admin/auth-email-events`.
- Raw reset/invite tokens are not stored in delivery events.
- Live email provider mode remains blocked/fail-closed.

## Still Not Implemented

- SSO/SAML/OIDC.
- Live password reset email delivery.
- Live production email delivery provider.
- Organization-wide MFA enforcement policy and enrollment reports.
- SMS/email OTP.
- Production rate-limit tuning from real usage.
- Unknown-device approval workflow.
- Device notification workflow.
- External security review.
- Full route-by-route production authorization audit for every historical CRM endpoint.
- Production identity provider integration.
- Customer-specific DPA/data processing terms.

## Remaining Paid-Pilot Auth Risks

The auth foundation is now suitable for a controlled friendly pilot, but the following should remain paid-pilot blockers unless explicitly waived:

- MFA foundation exists, but paid-pilot policy/enforcement and recovery operating process are not approved;
- no live production password reset delivery;
- no live production email invite delivery;
- no production-tuned login abuse/rate limiting;
- no external security review;
- no staging deployment drill with production-like secrets handling;
- no customer DPA/data policy approval.

## Dev-Header Policy

Dev-header auth remains available only in local/dev/test mode:

- `X-Organization-Id`
- `X-Actor-Id`
- `X-Branch-Id`
- `X-Platform-Admin-Id`

Production mode must require session auth for protected branch-admin and super-admin routes. Tests cover production rejection of dev-header-only access.

## Friendly-Pilot Allowance

For supervised friendly pilots, the system may use:

- seeded/demo users;
- email/password login;
- local/dev setup helpers;
- receive-only WABA/dev-ingest;
- supervised import/backfill.

It must not use:

- WABA send;
- Meta API send;
- live LLM;
- WhatsApp scraping;
- personal WhatsApp QR automation;
- secrets committed to repo.

## Next Auth Hardening Work

Recommended follow-up after Slice 13:

1. Add and verify a live email delivery provider for reset/invite links, or approve a written waiver for the first paid pilot.
2. Approve MFA rollout policy for managers/admins or sign a residual-risk waiver.
3. Decide whether SSO is required for the first paid branch pilot.
4. Tune rate-limit thresholds after real staging/friendly-pilot usage.
5. Run route-by-route authorization review for all historical CRM endpoints.
6. Run external security review before paid branch pilot.
