# Slice 9 Postgres/Docker + Backup/Restore Report

Generated: 2026-05-22

## Verdict

`FRIENDLY_PILOT_READY`

The local environment now has Docker Desktop available, a reachable Postgres database, Alembic migrations applied, demo seed verified, and backup/restore verified against a disposable restore database.

## Docker Findings

- Docker Desktop is installed and reachable.
- `docker compose config` passes.
- Base upstream image tags failed in this Docker Desktop state:
  - `postgres:16` failed with entrypoint/ELF corruption symptoms.
  - `redis:7` failed with entrypoint symptoms.
- Known-good temporary local override used for container creation:
  - `postgres:16-bookworm`
  - `redis:7-alpine`
- The repo `docker-compose.yml` was not modified.

## Postgres And Redis

- Postgres container: healthy.
- Redis container: healthy.
- `pg_isready` against `uios_property`: passed.
- Alembic current revision: `202605220001 (head)`.

## Seed

`make seed-demo` passed and was rerun idempotently.

Seeded demo counts:

| Entity | Count |
|---|---:|
| organizations | 1 demo org plus 1 tenant-isolation org in DB |
| branches | 2 |
| users | 5 |
| contacts | 10 |
| leads | 10 |
| listings | 20 |
| buyer_requests | 5 |
| tasks | 10 |
| conversations | 3 |
| WABA inbound demo messages | 5 |
| approvals | 3 |
| sold_comps | 8 |
| import_jobs | 1 |
| import_files | 1 |
| import_rows | 1 |

Seed fix applied:

- `scripts/dev_seed_demo_data.sh` now commits demo users before branch audit fields reference the demo actor.
- Import jobs are committed before import files reference them.

## Backup/Restore

Added scripts:

- `scripts/postgres_smoke_check.sh`
- `scripts/backup_postgres_demo.sh`
- `scripts/restore_postgres_demo.sh`
- `scripts/verify_postgres_restore.sh`

Verified flow:

1. Created dump under `results/postgres_backups/`.
2. Restored into disposable DB `uios_property_restore_check`.
3. Verified source and restore counts match for core tables.

Restore verification artifact:

- `results/postgres_backups/restore_verify_latest.json`

## Readiness Script

Command:

```bash
./scripts/pilot_readiness_check.sh
```

Result:

```text
PASS=28 WARN=0 FAIL=0
Pilot readiness verdict: FRIENDLY_PILOT_READY
```

Checked:

- required docs;
- backend route registration;
- forbidden outbound route scan;
- `make test`;
- property-core pytest;
- API pytest;
- frontend typecheck;
- frontend build;
- migration files and Alembic head;
- database connection;
- seed;
- Docker Compose config;
- Postgres smoke;
- backup;
- restore;
- restore verification;
- old UIOS dependency scan;
- secret scan.

## Safety Status

- Old UIOS repo mutation: none.
- Runtime dependency on old UIOS: none.
- WABA send endpoint: none.
- Meta API call: none.
- Live LLM call: none.
- Scraping/unofficial WhatsApp API: none.
- Secrets committed: none detected.

## Remaining Before Paid Branch Pilot

- Decide whether to pin known-good Docker images in `docker-compose.yml` or document deployment image policy.
- Verify deployment/staging environment.
- Assign support owner and escalation path.
- Add monitoring/logging around app health, DB, seed/import jobs, and backup failures.
- Define production backup retention and restore ownership.
- Complete real branch onboarding checklist with named client stakeholders.

## Next Recommended Slice

Slice 10 — Deployment/Support/Monitoring Readiness.

