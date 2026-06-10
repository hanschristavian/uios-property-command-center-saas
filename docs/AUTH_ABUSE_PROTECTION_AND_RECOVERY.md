# Auth Abuse Protection and Recovery

Date: 2026-05-31

Status: Slice 13.5 pilot hardening implemented. Slice 17 adds authenticator-app TOTP MFA foundation. Slice 18 adds an auth email delivery event foundation. Live email delivery remains unconfigured; reset and invite tokens are manual-copy only in local/friendly-pilot mode.

## Current Auth Status

Slice 13 introduced email/password auth, Argon2id hashes, HttpOnly cookie sessions, CSRF protection, single-active-session enforcement, and control-plane RBAC tests.

Slice 13.5 adds DB-backed abuse tracking, password reset token generation/confirmation, invite/accept/revoke flow, and session cleanup.

Slice 17 adds MFA setup and recovery-code flows for accounts that need a second factor before paid-pilot review.

Slice 18 adds `auth_email_delivery_events` so reset and invite delivery attempts are auditable. It does not send live email. Manual local/friendly-pilot mode records redacted email previews and returns raw reset/invite tokens once only in the API response.

## Threats

| Threat | Control |
|---|---|
| Brute force login | Failed login attempts are recorded in `auth_rate_limit_events`; repeated attempts are blocked with cooldown. |
| Credential stuffing | Per email+IP failed-login window blocks repeated attempts and writes login events. |
| Password reset abuse | Reset requests are limited per email and IP window; blocked attempts do not issue raw tokens. |
| Shared agent accounts | Single active session revokes prior sessions, branch managers can force logout, and MFA can be enabled for named accounts. |
| Stale sessions | `scripts/session_cleanup.py` expires past-due sessions and revokes sessions for disabled users. |
| Support/admin misuse | Branch/super-admin access is role scoped; support access remains reason-audited. |

## Rate-Limit Strategy

Pilot implementation is DB-backed, not Redis-backed:

- login: 5 failed attempts per email+IP window;
- login cooldown: 15 minutes;
- account lock after repeated failures across attempts;
- password reset: 3 requests per email per hour;
- password reset: 10 requests per IP per hour.

Production can replace or augment this with Redis, WAF, or provider-level controls without changing the API contract.

## Account Lockout / Cooldown

User rows track:

- `failed_login_count`;
- `locked_until`;
- `auth_status`.

Successful login resets failed count and clears lock. Password reset also clears failed count and lock when the token is valid.

## Password Reset Strategy

Endpoints:

- `POST /auth/request-password-reset`
- `POST /auth/confirm-password-reset`

Rules:

- request response is generic to avoid user enumeration;
- raw reset token is never stored;
- token hash is stored in `auth_password_reset_tokens`;
- raw token is returned once only in local/friendly-pilot manual-copy mode;
- production without email delivery does not expose raw tokens;
- confirming reset revokes active sessions.

## Invite User Strategy

Endpoints:

- `POST /branch-admin/users/invite`
- `GET /branch-admin/invites`
- `POST /branch-admin/invites/{invite_id}/revoke`
- `POST /auth/accept-invite`

Rules:

- invite creation requires branch manager/HQ/super-admin context;
- agent invites check available seat capacity before token creation;
- raw invite token is never stored;
- raw invite token is returned once only in local/friendly-pilot manual-copy mode;
- accepting an agent invite assigns an active seat if capacity remains;
- revoked, expired, or reused invites fail closed.

## Manual Token-Copy Pilot Mode

Manual-copy mode is allowed only for local/friendly-pilot operation where no email delivery is configured. UI labels must make clear:

- token is display once only;
- no email was sent;
- no client message was sent;
- this is not production email recovery.

## Auth Email Delivery Foundation

Auth email delivery is currently event-only:

- `auth_email_delivery_events` stores recipient, template type, delivery mode, status, blocked reason, and redacted body preview;
- password reset and invite requests create delivery events;
- `/branch-admin/auth-email-events` lets branch admins review reset/invite delivery status;
- raw reset/invite tokens are not stored in delivery events;
- `AUTH_EMAIL_DELIVERY_MODE=smtp` is intentionally blocked until a provider implementation exists.

## Future Email Delivery

Before paid pilot, choose and configure an email delivery provider for:

- password reset links;
- invite links;
- login/security alerts;
- unknown-device notices if implemented.

Provider keys must stay outside the repo.

## MFA/OTP Status

The repo now has a TOTP MFA foundation:

- authenticator-app setup from `/account/security`;
- short-lived MFA login challenge after password verification;
- one-time recovery codes stored only as hashes;
- audited setup, disable, failed-code, and successful MFA login events.

Paid pilot still needs an explicit rollout decision:

- require MFA for branch managers/HQ/admins;
- define recovery support process;
- decide whether agents need MFA immediately; or
- written risk acceptance that MFA is deferred.

## SSO Decision

SSO/SAML/OIDC remains deferred. The current local auth foundation is sufficient for friendly pilot and staging drills, not enterprise SSO.

## Acceptance Criteria

- rate-limit event table exists;
- repeated failed login blocks later attempts;
- reset request limits block token issuance;
- reset tokens are stored only as hashes;
- reset confirmation changes password and revokes sessions;
- invite token is stored only as hash;
- invite acceptance creates/activates a user;
- agent invite acceptance assigns a seat;
- revoked/reused/expired invites fail;
- session cleanup supports dry-run and apply;
- TOTP MFA setup/login/recovery-code tests pass;
- auth email delivery events are created for reset/invite flows without storing raw tokens;
- no WABA send, Meta API, live LLM, scraping, QR automation, secrets, or old UIOS runtime dependency is added.
