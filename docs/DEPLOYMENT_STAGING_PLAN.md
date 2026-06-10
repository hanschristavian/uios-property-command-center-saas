# Deployment Staging Plan

Date: 2026-05-23

## Purpose

This plan defines how to move UIOS Property Command Center SaaS from local friendly-pilot readiness into a controlled staging deployment without weakening UIOS operating law.

Current target verdict: `FRIENDLY_PILOT_READY`.

Paid branch pilot remains blocked until staging, monitoring, support ownership, onboarding, and billing/data-policy gates are verified.

## Docker Image Policy

The local Docker path is pinned to known-good images:

- API: `python:3.12-bookworm`
- Worker: `python:3.12-bookworm`
- Web: `node:22-bookworm-slim`
- Postgres: `postgres:16-bookworm`
- Redis: `redis:7-alpine`

Reason:

- Slice 9 verified that floating `postgres:16` and `redis:7` failed on the local Docker Desktop state.
- `postgres:16-bookworm` and `redis:7-alpine` passed Docker health checks, Alembic migration, demo seed, backup, restore, and restore count verification.
- A later Docker build hardening pass verified API/worker/web builds against bookworm variants after `python:3.12-slim` showed corrupted shared-library symptoms during `pip install`.
- Pinned tags make local/staging behavior more reproducible than floating major tags.
- The repo root `.dockerignore` must stay in place so local `.venv`, `node_modules`, `.next`, reports, logs, data, and local env files do not enter Docker build context.

Policy:

- Do not move to floating image tags for staging.
- Image upgrades require a readiness rerun:
  - `docker compose config`
  - DB health check
  - Alembic upgrade
  - seed demo
  - backup/restore
  - `./scripts/docker_build_health_check.sh`
  - `./scripts/pilot_readiness_check.sh`
  - `./scripts/deployment_readiness_check.sh`

## Local Docker Deployment

Local deployment is the canonical pre-staging smoke path.

```bash
cd /Users/hanschristavian/uios-property-command-center-saas
docker compose up -d postgres redis
PYTHONPATH=../../packages/property_core:.. ../../.venv/bin/alembic -c apps/api/alembic.ini upgrade head
make seed-demo
./scripts/pilot_readiness_check.sh
./scripts/deployment_readiness_check.sh
```

If the API/web/worker containers are needed:

```bash
docker compose up --build
```

If image build health needs to be checked without resetting volumes:

```bash
docker compose build --no-cache api worker web
./scripts/docker_build_health_check.sh
```

Do not run `docker system prune --volumes` or `docker compose down --volumes` unless deleting the local demo database is intentional.

Do not put real secrets into `.env` for local demo. Use `.env.example` as the template and keep live integration tokens out of repo files.

## Staging Hosting Options

| Option | Fit | Advantages | Risks / Notes |
|---|---|---|---|
| Small VPS with Docker Compose | Best first staging path | Closest to local Compose, easy backup/restore drills, predictable Postgres control | Requires server hardening, firewall, log rotation, backup storage |
| Railway | Good demo/staging path | Managed Postgres option, quick deploys, simple env management | Less control over backup/restore internals, costs scale with services |
| Fly.io | Good technical staging path | Docker-native, regional deploy options, persistent volumes possible | Operational complexity higher than Railway |
| Render | Acceptable web/API staging path | Simple service split, managed Postgres | Worker/Redis and backup workflow need explicit setup |

Recommended first staging path:

1. VPS or managed platform with Docker Compose for API, web, worker, Redis.
2. Managed Postgres or Compose Postgres depending pilot risk tolerance.
3. Keep WABA receive-only/dev-ingest until a separate live integration slice is approved.

## Environment Variable Policy

Required for local/staging:

- `DATABASE_URL`
- `REDIS_URL`
- `APP_ENV`
- `APP_VERSION`

Forbidden in repo:

- real WABA/Meta tokens;
- OpenAI/Anthropic keys;
- customer database passwords;
- Telegram tokens;
- customer PII exports.

Rules:

- Use platform secret manager or server-local env file outside version control.
- `.env.example` may contain placeholders only.
- Missing live integration secrets must block integration use.
- No logs may print token values.

## Database Migration Flow

For staging:

```bash
cd apps/api
PYTHONPATH=../../packages/property_core:.. ../../.venv/bin/alembic -c alembic.ini current
PYTHONPATH=../../packages/property_core:.. ../../.venv/bin/alembic -c alembic.ini upgrade head
PYTHONPATH=../../packages/property_core:.. ../../.venv/bin/alembic -c alembic.ini current
```

Rules:

- Back up before migration in any non-disposable environment.
- Never run destructive reset against a customer DB.
- Migration failure blocks deployment.
- Migration success is not enough; API import, DB health, and readiness checks must pass after migration.

## Seed / Demo Flow

Seed is allowed only for local demo or explicitly marked staging demo tenants.

```bash
make seed-demo
cat results/demo_seed_manifest.json
```

Do not seed demo data into a real customer production tenant.

## Backup / Restore Flow

Local demo scripts:

```bash
./scripts/postgres_smoke_check.sh
./scripts/backup_postgres_demo.sh
./scripts/restore_postgres_demo.sh
./scripts/verify_postgres_restore.sh
```

Staging policy:

- Backup before migration.
- Restore into disposable DB or isolated staging environment.
- Verify counts and app health after restore.
- Paid pilot requires a named backup owner and restore owner.

## Rollback Flow

Rollback criteria:

- migration fails;
- API cannot start;
- DB health fails;
- tenant guard fails;
- route safety detects outbound send path;
- approval guard fails;
- restore test fails after backup policy change.

Rollback steps:

1. Stop new API/worker/web deployment.
2. Restore previous image/version.
3. Restore DB from verified backup only if migration/data mutation caused corruption.
4. Run health/readiness checks.
5. Record incident and customer-facing status note if a pilot tenant was affected.

## No-Send Safety Policy

Staging must preserve:

- no WABA send endpoint;
- no Meta API call;
- no live LLM call;
- no autonomous client outbound;
- approvals change draft state only;
- WABA webhook/dev ingest remains receive-only unless a separate explicit live integration slice is approved.

Route safety command:

```bash
PYTHONPATH=packages/property_core:apps/api .venv/bin/python - <<'PY'
from app.main import app
print([route.path for route in app.routes if "send" in route.path.lower()])
PY
```

Expected:

```text
[]
```
