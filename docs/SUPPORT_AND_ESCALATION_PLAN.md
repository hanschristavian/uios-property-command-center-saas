# Support And Escalation Plan

Date: 2026-05-23

## Scope

This plan covers friendly pilot support for UIOS Property Command Center SaaS. It is not a production SLA until a paid pilot contract assigns named support owners and escalation channels.

## Owners

| Role | Current Owner | Paid-Pilot Requirement |
|---|---|---|
| Primary support owner | Hans / implementation owner | Must be assigned by name before paid pilot |
| Backup support owner | TBD | Required before paid pilot |
| Technical deploy owner | Hans / Codex-assisted local operator | Required before staging handoff |
| Customer branch owner | TBD per pilot | Required before data onboarding |
| Data QA owner | TBD | Required before recurring imports |

## Incident Categories

| Category | Examples | Friendly-Pilot Response Target |
|---|---|---|
| P0 Safety | send endpoint appears, unauthorized outbound path, tenant leak | Stop demo/pilot immediately; same-day fix or rollback |
| P1 Data Access | DB down, migrations failed, tenant guard failed | Same day during pilot hours |
| P1 Auth Abuse | login lockouts, MFA failures, reset abuse, invite misuse, unexpected session revocation | Same day during pilot hours |
| P2 Workflow Blocker | imports blocked, WABA inbox broken, approval queue broken | 1 business day |
| P3 Data Quality | unknown areas, duplicates, rejected rows, stale listings | 2-3 business days |
| P4 Enhancement | UI polish, new dashboard card, extra report | Planned backlog |

## Escalation Steps

1. Confirm incident category.
2. Preserve evidence:
   - command output;
   - readiness report;
   - relevant audit log ids;
   - screenshots if UI issue.
3. Check no-send safety first.
4. Check tenant/org context.
5. Check DB and migration state.
6. Check auth state if the issue involves access:
   - failed login events;
   - rate-limit events;
   - reset token status;
   - invite status;
   - MFA status and recent MFA login events;
   - session cleanup output.
7. Check recent imports or source evidence.
8. Decide:
   - continue;
   - disable affected workflow;
   - rollback;
   - pause pilot.
9. Send customer update if branch users are affected.

## Customer Communication Templates

### Initial Acknowledgement

```text
We are checking the issue now. We have not enabled any automatic outbound messaging, and no client messages are sent by the system without human approval. We will update you once we know whether this is data, workflow, or environment related.
```

### Safety Block

```text
The system blocked the action because a required safety condition was missing. This is expected fail-closed behavior. We will either fix the missing configuration/evidence or keep the action disabled.
```

### Import Quality Issue

```text
Some rows were staged with warnings or rejected during preview. We will review the source evidence, duplicate keys, area parsing, and request type before committing anything into the CRM.
```

### Auth Recovery Issue

```text
We are checking the account recovery state now. Password reset and invite tokens are manual-copy only in the friendly pilot, and no email or client message is sent automatically. We will verify the token status, rate-limit events, and session logs before taking action.
```

### Auth Email Delivery Issue

```text
We are checking the auth email delivery event now. The current friendly-pilot foundation records reset and invite delivery attempts but does not send live email. We will verify the delivery event status, blocked reason, token lifecycle, and session logs before issuing or revoking any access.
```

### MFA Recovery Issue

```text
We are checking the MFA state now. Authenticator MFA uses local account security controls and recovery codes; no client message is sent by this workflow. We will verify the account, MFA event logs, recovery-code status, and active sessions before changing access.
```

### Resolution

```text
The issue has been resolved and verified with the readiness checks. We will continue monitoring the affected workflow and include the finding in the pilot QA notes.
```

## Rollback Criteria

Rollback or pause the pilot if any are true:

- forbidden outbound route appears;
- tenant isolation test fails;
- approval policy test fails;
- migration corrupts or blocks core data access;
- DB restore cannot be verified;
- WABA receive-only flow creates outbound side effects;
- source evidence is missing for a critical import batch;
- customer data appears under the wrong organization/branch.

## Paid Pilot Requirements

Before paid branch pilot:

- primary support owner assigned;
- backup support owner assigned;
- branch customer owner assigned;
- escalation channel agreed;
- response targets accepted;
- rollback owner assigned;
- data QA owner assigned;
- onboarding checklist signed off.
- auth recovery owner assigned;
- policy for reset/invite manual token handling accepted.
- MFA rollout and recovery support policy accepted.
- MFA recovery drill run and attached as evidence.
- live reset/invite email delivery provider verified, or an explicit written waiver accepted.
- monitoring alert responder path tested with `make monitoring-alert-drill` and external alert evidence attached.
