# Auth MFA TOTP Foundation

Date: 2026-05-31

Status: Slice 17 complete for local/friendly-pilot foundation. This is not a full enterprise identity program.

## What Exists

- Authenticator-app TOTP setup for logged-in users.
- Short-lived MFA login challenge after a correct password for MFA-enabled users.
- Single-use recovery codes displayed once during setup.
- Recovery codes stored only as hashes.
- MFA setup, failed verification, successful verification, and disable events are logged/audited.
- Frontend flows on `/login` and `/account/security`.

## API Endpoints

- `GET /auth/mfa/status`
- `POST /auth/mfa/setup/start`
- `POST /auth/mfa/setup/confirm`
- `POST /auth/mfa/verify-login`
- `POST /auth/mfa/disable`

## Data Model

User MFA fields:

- `mfa_status`
- `mfa_required`
- `mfa_totp_secret`
- `mfa_enabled_at`
- `mfa_last_verified_at`

Recovery-code table:

- `auth_mfa_recovery_codes`

## Safety Rules

- Password-only login does not issue a session when MFA is enabled.
- Setup/disable requires an authenticated session and CSRF token.
- Recovery codes are one-time use.
- Raw recovery codes are returned once during setup only.
- Session tokens are still HttpOnly cookies; no raw session token is exposed to the frontend.

## Remaining Paid-Pilot Decisions

- Decide whether managers/HQ/admins must enroll before paid pilot.
- Decide whether agents must enroll immediately or later.
- Define support process for lost authenticator devices.
- Decide whether SSO is required for the first paid branch pilot.
- Complete external security review before paid branch pilot.
