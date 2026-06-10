# Auth Email Delivery Foundation

Date: 2026-05-31

Status: repo-local foundation complete. Live email sending is not implemented and remains fail-closed.

## Purpose

Password reset and user invite flows need an auditable email-delivery path before paid-pilot review. This slice adds the internal delivery event model and UI visibility without adding a live email provider, secrets, SMTP calls, or any client-facing outbound automation.

## Current Mode

Auth email delivery supports three explicit modes:

| Mode | Behavior |
|---|---|
| `manual` | Default for local/dev/test. Creates an auditable auth email event and returns the raw reset/invite token once in the API response for manual copy. No email is sent. |
| `disabled` | Creates a blocked auth email event. No raw token is returned except where the underlying manual pilot flow explicitly allows it. |
| `smtp` | Reserved for future provider integration. It currently creates a blocked event with `smtp_provider_not_implemented`. |

The API never silently falls back to live delivery. If delivery is not configured, it records the blocked reason.

## Data Model

Migration:

- `apps/api/app/db/migrations/versions/202605310005_auth_email_delivery_events.py`

Table:

- `auth_email_delivery_events`

Stored fields include:

- organization, user, invite, and password-reset token references;
- recipient email;
- template type (`PASSWORD_RESET` or `USER_INVITE`);
- subject and redacted body preview;
- delivery mode;
- status (`MANUAL_TOKEN_AVAILABLE`, `BLOCKED`, or future `QUEUED`/`SENT`);
- blocked reason;
- provider message ID placeholder;
- metadata that explicitly records `raw_token_stored=false` and `live_email_sent=false`.

Raw reset tokens and invite tokens are not stored in this table.

## API Behavior

Password reset:

- `POST /auth/request-password-reset`
- Creates a password reset token hash.
- Creates an auth email event.
- Returns `dev_reset_token` once only when local/dev/test manual mode is allowed.
- In production without a provider, returns a generic response and blocked email status.

User invite:

- `POST /branch-admin/users/invite`
- Creates an invite token hash.
- Creates an auth email event.
- Returns `dev_invite_token` once only when local/dev/test manual mode is allowed.
- In production without a provider, the invite is created but email delivery is blocked until a provider is configured.

Event review:

- `GET /branch-admin/auth-email-events`
- Branch-admin/HQ/super-admin scoped.
- Shows delivery event status and blocked reason.
- Does not expose raw tokens.

## Frontend Behavior

The branch-admin UI includes:

- `/branch-admin/auth-email-events`
- reset and invite UI copy that states no live email is sent;
- manual-copy token warning for local/friendly-pilot mode.

## Environment Variables

Current variables:

- `AUTH_EMAIL_DELIVERY_MODE=manual|disabled|smtp`
- `AUTH_EMAIL_FROM=no-reply@example.test`
- `AUTH_EMAIL_BASE_URL=http://localhost:3000`

Future provider variables must stay outside the repo. Examples may be documented in `.env.example`, but real provider secrets must never be committed.

## Safety Rules

- No live SMTP/provider call exists in this slice.
- No WABA send, Meta API, live LLM, scraping, or QR automation is added.
- Raw reset/invite tokens are stored only as hashes in their token tables.
- Raw tokens may be returned once in local/dev/test manual-copy mode only.
- Email provider mode remains blocked until explicitly implemented and reviewed.

## Paid-Pilot Requirement

Before `PAID_BRANCH_PILOT_READY`, the project still needs:

- selected email provider or explicit written waiver;
- provider secrets configured outside the repo;
- staging delivery test with non-customer test addresses;
- bounce/failure monitoring plan;
- support runbook for reset/invite delivery issues;
- external security review of token handling and delivery flow.

