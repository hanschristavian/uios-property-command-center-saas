# Auth MFA Rollout Policy

Date: 2026-05-31

Status: Local/friendly-pilot policy foundation. Not yet approved for a named paid pilot.

## Purpose

Slice 17 added authenticator-app TOTP MFA. Slice 17.5 defines how MFA should be rolled out and recovered operationally before this SaaS can be considered paid-pilot ready.

This document is policy guidance, not client approval. The paid-pilot gate remains blocked until the rollout choice, recovery owner, and SSO decision are explicitly approved.

## Rollout Scope

Recommended first paid-pilot posture:

| Role | MFA posture |
|---|---|
| `SUPER_ADMIN` | Required before paid pilot |
| `SUPPORT_ADMIN` | Required before paid pilot |
| `BILLING_ADMIN` | Required before paid pilot |
| `HQ_ADMIN` | Required before paid pilot |
| `BRANCH_OWNER` | Required before paid pilot |
| `BRANCH_MANAGER` | Required before paid pilot |
| `IMPLEMENTATION_CONSULTANT` | Required before paid pilot if granted customer data access |
| `AGENT` | Optional for friendly pilot; decide before paid pilot |
| `VIEWER` | Optional unless customer policy requires it |

## Required Evidence Before Paid Pilot

- named MFA rollout owner;
- named MFA recovery/support owner;
- list of accounts that must enroll before launch;
- confirmation that each required manager/admin account has enrolled;
- recovery-code handling instructions accepted by the pilot client;
- SSO decision recorded as `waived`, `deferred`, `required`, or provider-specific;
- external security review confirms the MFA flow and recovery process.

## Recovery Policy

Lost authenticator device:

1. Confirm requester identity through the agreed support channel.
2. Verify tenant, branch, role, and support ticket/reason.
3. Check recent `login_events` for suspicious failed MFA or session activity.
4. Use recovery code if the user still has one.
5. If support disables MFA, record the reason, revoke active sessions, and require re-enrollment.
6. Do not send credentials, reset links, recovery codes, or MFA secrets through WhatsApp.

Recovery-code handling:

- generated once during setup;
- displayed once to the user;
- stored only as hashes;
- single-use;
- never copied into support tickets unless explicitly redacted and approved.

## Friendly Pilot Allowance

For a supervised friendly pilot, the system may run with MFA optional if:

- the branch understands this is not paid-pilot security posture;
- no WABA send/live Meta path exists;
- imports remain supervised;
- support owner knows the recovery flow;
- paid-pilot evidence tracker remains blocked.

## SSO Decision

SSO/SAML/OIDC is deferred unless a paid pilot requires it. A paid pilot can proceed only if the SSO row in the gate evidence is either:

- approved as not required for the pilot scope;
- approved as deferred with expiry date;
- implemented and verified separately.

## Stop Conditions

Pause paid-pilot launch if:

- a required admin/manager cannot enroll;
- recovery owner is not named;
- recovery-code procedure is not accepted;
- suspicious MFA failures are observed without review;
- SSO decision is missing;
- external security review flags the flow as unacceptable.
