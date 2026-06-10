# Monitoring And Logging Plan

Date: 2026-05-23

## Purpose

This plan defines the minimum monitoring and logging posture for friendly pilot and the additional controls required before paid branch pilot.

## Health Checks

### API

Check:

- `GET /health`
- `GET /version`
- API import check through `.venv/bin/python`
- FastAPI route registry includes required routes
- forbidden outbound route scan returns no send routes

Friendly pilot target:

- manual check before each demo;
- readiness script check before each pilot milestone.

Paid pilot target:

- automated HTTP uptime check every 1-5 minutes;
- alert on non-200 health response.

### Frontend

Check:

- `npm --prefix apps/web run typecheck`
- `npm --prefix apps/web run build`
- browser smoke test for dashboard, imports, WABA inbox, approvals, manager, HQ.

Paid pilot target:

- external uptime check for the web URL;
- basic console-error smoke after deploy.

### Database

Check:

- DB connection with SQLAlchemy;
- `select 1`;
- Alembic current revision;
- core table counts after seed/import;
- backup/restore status.

Paid pilot target:

- connection pool error alerts;
- disk/volume usage alerts;
- backup job success/failure alert.

### Worker

Current worker is skeleton/local-job ready.

Check:

- worker process starts;
- Redis reachable;
- import/matching/dashboard jobs do not crash;
- failed job queue is inspected manually.

Paid pilot target:

- failed job count alert;
- queue depth alert;
- worker heartbeat.

### WABA Receive-Only Event Health

MVP WABA remains receive-only/dev-ingest.

Monitor:

- inbound event count;
- conversations with `NEEDS_REPLY`;
- draft creation count;
- approvals waiting;
- `outbound_sent` remains false.

Alert conditions:

- inbound events stop during a test window;
- WABA event parsing errors rise;
- approval queue grows without owner;
- any outbound-looking route appears.

## Audit Log Monitoring

Audit-critical events:

- lead created/updated/assigned/status/note;
- listing imported/updated;
- buyer request created/imported;
- match run;
- task created/completed;
- WABA inbound ingested;
- draft created;
- approval submitted/approved/rejected;
- import preview/commit;
- sold comp created;
- value check run;
- analytics snapshot generated.

## Auth Abuse And Recovery Monitoring

Monitor these auth/security signals during friendly pilot:

- `auth_rate_limit_events` by `event_type`;
- repeated `LOGIN_BLOCKED`;
- repeated `PASSWORD_RESET_BLOCKED`;
- `login_events` with `LOGIN_FAILED`, `PASSWORD_RESET_REQUEST`, `PASSWORD_RESET_CONFIRMED`, `INVITE_ACCEPTED`, `SESSION_REVOKED`, `MFA_SETUP_CONFIRMED`, `MFA_LOGIN_FAILED`, and `MFA_LOGIN_SUCCESS`;
- pending `user_invites` near expiry;
- reused/revoked/expired invite acceptance attempts;
- reset token creation without confirmation;
- `auth_email_delivery_events` with `BLOCKED` or `smtp_provider_not_implemented`;
- reset/invite delivery events where no follow-up completion occurs;
- repeated MFA failures or recovery-code use;
- session cleanup dry-run counts.

Friendly pilot checks are manual:

```bash
PYTHONPATH=packages/property_core:apps/api .venv/bin/python scripts/session_cleanup.py
make mfa-recovery-drill
```

Use `--apply` only after confirming the environment is local/staging and not an unknown production DB.

Paid pilot target:

- alert when login blocks exceed baseline;
- alert when reset blocks exceed baseline;
- alert when MFA failures exceed baseline;
- daily invite review;
- daily auth email event review while live provider delivery is disabled;
- daily admin/manager MFA enrollment review once rollout policy is approved;
- attach `results/auth/mfa_recovery_drill/latest.json` to paid-pilot security evidence;
- scheduled session cleanup;
- external security review of rate-limit thresholds.

Paid pilot target:

- daily audit sample review;
- alert on failed audit writes;
- monthly export for customer success review.

## Error Logs

Local locations:

- command logs under `results/pilot_readiness/logs/`;
- health output under `results/health/`;
- backup/restore output under `results/postgres_backups/`;
- Docker logs via `docker compose logs api worker web postgres redis`.

Staging locations:

- platform log stream for API/web/worker;
- Postgres logs or provider DB events;
- backup job logs;
- deployment logs.

Rules:

- Do not log tokens or secrets.
- Do not log full customer message bodies in high-volume operational logs.
- Raw source evidence may be stored in DB where policy allows, but should not be copied into generic runtime logs.
- Redact phone numbers in support tickets unless needed for incident diagnosis.

## Daily Friendly-Pilot Health Checklist

1. Run `./scripts/deployment_readiness_check.sh`.
2. Confirm API health and version.
3. Confirm DB reachable.
4. Confirm no send endpoint exists.
5. Confirm latest seed/import/backup status if using demo DB.
6. Review WABA conversations needing reply.
7. Review approval queue.
8. Review overdue actions and manager leakage cards.
9. Review import warnings/rejected rows.
10. Record blockers in `docs/CURRENT_MVP_STATUS.md` or the pilot tracker.

## Paid-Pilot Monitoring Blockers

Before `PAID_BRANCH_PILOT_READY`:

- choose monitoring provider or platform-native checks;
- define alert channel;
- assign primary and backup responder;
- test at least one synthetic API failure alert;
- test backup failure alert or manual equivalent;
- document log access control.

## Monitoring Alert Drill

Slice 16 adds a local/external-capable monitoring alert drill.

Run:

```bash
make monitoring-alert-drill
```

Equivalent direct command:

```bash
./scripts/monitoring_alert_drill.sh
```

Outputs:

```text
results/monitoring_alert_drill/latest.json
results/monitoring_alert_drill/latest.md
```

Default local mode checks:

- required monitoring/support docs;
- FastAPI route safety;
- local DB health;
- obvious secret scan;
- old UIOS runtime dependency scan for `apps/` and `packages/`;
- synthetic alert payload generation with no-send safety boundaries.

Expected current verdict:

```text
MONITORING_ALERT_DRILL_LOCAL_PASS_EXTERNAL_ALERT_BLOCKED
```

This means the local drill passed, but paid-pilot monitoring is still blocked until external API/web uptime checks and real alert evidence exist.

Strict external mode:

```bash
MONITORING_DRILL_API_URL=https://api-staging.example.com \
MONITORING_DRILL_WEB_URL=https://uios-staging.example.com \
MONITORING_ALERT_EVIDENCE=/path/to/alert-evidence.md \
./scripts/monitoring_alert_drill.sh --require-external
```

Do not mark paid-pilot monitoring verified until strict external mode passes or equivalent monitoring-provider evidence is attached.
