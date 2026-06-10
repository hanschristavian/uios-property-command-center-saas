# Paid Branch Pilot Gate

Date: 2026-05-23

Current gate status: `BLOCKED_FOR_PAID_BRANCH_PILOT`

Current supported verdict: `FRIENDLY_PILOT_READY`

## Checklist

| Gate | Status | Evidence / Requirement |
|---|---|---|
| Docker image policy approved | DONE | `docker-compose.yml` pins `postgres:16-bookworm` and `redis:7-alpine` after Slice 9 verification. |
| Staging deployment verified | BLOCKED | Needs named staging target and deployment run. |
| Monitoring verified | LOCAL_DRILL_ONLY | Local monitoring alert drill exists and passes repo-local checks; external uptime/alert evidence is still required. |
| Backup/restore verified | DONE_LOCAL | Local demo backup/restore verified; staging/prod retention policy still required. |
| Support owner assigned | PARTIAL | Hans/implementation owner for friendly pilot; paid pilot needs primary and backup named owners. |
| Onboarding client checklist complete | BLOCKED | Requires specific branch/client data and sign-off. |
| DPA/data policy ready | BLOCKED | Needs client-specific data processing/privacy terms. |
| WABA live-send scope decided | DONE_FOR_MVP | Live send is explicitly out of scope; receive-only/dev-ingest plus draft/approval only. |
| No unauthorized outbound | DONE | Readiness route scan passes; no send endpoint exists. |
| Billing/payment plan defined | BLOCKED | Pricing exists; payment/billing operating process not assigned. |
| Commercial control plane foundation | DONE_FOUNDATION | Slice 12 adds platform admins, subscriptions, seats, sessions, WABA branch config, routing, and metrics. Production SSO/RBAC and billing provider integration remain blocked. |
| Deployment rollback tested | BLOCKED | Local restore tested; deployment rollback not yet tested. |
| Monitoring escalation tested | BLOCKED | No external alert drill yet. |
| Commercial control-plane backtest | DONE | Slice 12.5 backtests super-admin, subscriptions/seats, branch admin, sessions, receive-only WABA config, round-robin routing, metrics, UX smoke, route safety, and old-UIOS dependency scan. Slice 13 adds production-auth foundation tests. |
| Production auth/RBAC foundation | DONE_FOUNDATION | Slice 13 adds email/password login, Argon2id hashes, HttpOnly cookie sessions, server-side session validation, CSRF for unsafe cookie-auth requests, single-session enforcement, and tested branch/super-admin route permissions. See `docs/AUTH_RBAC_PRODUCTION_DESIGN.md`. |
| Auth abuse protection | DONE_FOUNDATION | Slice 13.5 adds DB-backed login/reset rate-limit events, reset cooldowns, invite/recovery event logging, and session cleanup. Production threshold tuning still needs real usage data. |
| Password reset / invite flow | DONE_PILOT_MODE | Slice 13.5 adds password reset and invite/accept/revoke flows with hashed tokens. Raw tokens are display-once manual-copy only in local/friendly-pilot mode. |
| Auth email delivery foundation | DONE_FOUNDATION | Slice 18 adds `auth_email_delivery_events`, reset/invite delivery event creation, branch-admin event review, redacted previews, and fail-closed provider status. Live email sending is still not implemented. |
| Auth hardening and security review | BLOCKED | Slice 17 adds TOTP MFA foundation and Slice 18 adds email-delivery event tracking, but MFA rollout approval, SSO decision/waiver, live password reset/invite email delivery or written waiver, unknown-device approval, production rate-limit tuning, and external security review remain open before paid branch pilot. |
| Paid-pilot evidence checker | DONE_FOUNDATION | `scripts/paid_pilot_gate_check.py`, `scripts/paid_pilot_gate_check.sh`, and `docs/PAID_PILOT_GATE_EVIDENCE.md` exist. Current checker verdict remains `PAID_PILOT_GATE_BLOCKED` until evidence is resolved. |
| Monitoring alert drill | LOCAL_DRILL_ONLY | `scripts/monitoring_alert_drill.py` and `make monitoring-alert-drill` exist. Current verdict is `MONITORING_ALERT_DRILL_LOCAL_PASS_EXTERNAL_ALERT_BLOCKED` until real external alert evidence exists. |

## Gate Rule

Do not mark `PAID_BRANCH_PILOT_READY` until every `BLOCKED` or `PARTIAL` item above is resolved with evidence.

The system may remain `FRIENDLY_PILOT_READY` for supervised demos and friendly branch pilots where:

- WABA is receive-only or dev-ingest only;
- all imports are supervised preview/commit;
- no autonomous outbound exists;
- branch users understand this is not production enterprise deployment.

## Required Evidence Before Paid Pilot

- staging URL and environment owner;
- deployment run log;
- migration run log;
- backup/restore run log in staging or target environment;
- monitoring alert test;
- support owner and backup owner;
- client onboarding checklist;
- DPA/data policy approval;
- billing/payment operating plan;
- rollback drill.
- production auth/RBAC verification evidence and security review or written waiver.
- live email delivery evidence for reset/invite links, or explicit paid-pilot waiver.

## Evidence Tracker

Use:

```bash
make paid-pilot-gate-check
```

Current expected verdict:

```text
PAID_PILOT_GATE_BLOCKED
```

Strict paid-pilot promotion check:

```bash
./scripts/paid_pilot_gate_check.sh --require-ready
```

This must fail until every required evidence item is approved, signed, waived, or verified.
