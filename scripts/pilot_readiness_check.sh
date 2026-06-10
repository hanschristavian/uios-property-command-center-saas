#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="python3"
if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
fi

RESULTS_DIR="$ROOT_DIR/results/pilot_readiness"
LOG_DIR="$RESULTS_DIR/logs"
STATUS_FILE="$RESULTS_DIR/status.tsv"
BLOCKERS_FILE="$RESULTS_DIR/blockers.txt"
mkdir -p "$LOG_DIR"
: >"$STATUS_FILE"
: >"$BLOCKERS_FILE"

PASS_COUNT=0
WARN_COUNT=0
FAIL_COUNT=0

record_status() {
  local key="$1"
  local status="$2"
  local note="${3:-}"
  printf "%s\t%s\t%s\n" "$key" "$status" "$note" >>"$STATUS_FILE"
}

pass() {
  echo "PASS: $1"
  PASS_COUNT=$((PASS_COUNT + 1))
}

warn() {
  echo "WARN: $1"
  WARN_COUNT=$((WARN_COUNT + 1))
}

fail() {
  echo "FAIL: $1"
  FAIL_COUNT=$((FAIL_COUNT + 1))
  printf "%s\n" "$1" >>"$BLOCKERS_FILE"
}

run_logged() {
  local key="$1"
  local label="$2"
  shift 2
  local log="$LOG_DIR/${key}.log"
  echo "CHECK: $label"
  if "$@" >"$log" 2>&1; then
    pass "$label"
    record_status "$key" "PASS" "$label"
    return 0
  fi
  fail "$label (see results/pilot_readiness/logs/${key}.log)"
  record_status "$key" "FAIL" "$label"
  return 1
}

echo "UIOS Property Command Center SaaS pilot readiness check"
echo "root=$ROOT_DIR"
echo "python=$PYTHON_BIN"

required_docs=(
  "README.md"
  "AGENTS.md"
  "docs/CURRENT_MVP_STATUS.md"
  "docs/PILOT_DEMO_SCRIPT.md"
  "docs/PILOT_ONBOARDING_CHECKLIST.md"
  "docs/PILOT_SUCCESS_METRICS.md"
  "docs/13_PRICING_AND_ENTERPRISE_GTM.md"
  "docs/audits/UIOS_CORE_PORT_MAP.md"
  "docs/audits/UIOS_AGENT_WORKFLOW_PARITY_AUDIT.md"
  "docs/READINESS_VERDICT_POLICY.md"
)

docs_ok=1
for path in "${required_docs[@]}"; do
  if [[ -s "$path" ]]; then
    pass "doc present: $path"
  else
    fail "doc missing or empty: $path"
    docs_ok=0
  fi
done
if [[ "$docs_ok" -eq 1 ]]; then
  record_status "docs" "PASS" "required readiness docs present"
else
  record_status "docs" "FAIL" "required readiness docs missing"
fi

run_logged "backend_routes" "backend imports and required routes registered" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" - <<'PY'
from app.main import app

required = {
    "/health",
    "/version",
    "/agent/actions/today",
    "/search/listings",
    "/search/listings/full",
    "/search/buyer-requests",
    "/imports",
    "/deal-radar",
    "/analytics/branch",
    "/analytics/hq",
    "/waba/webhook/dev-ingest",
    "/conversations/{conversation_id}/draft-reply",
    "/approvals/{approval_id}/approve",
    "/approvals/{approval_id}/reject",
}
paths = {route.path for route in app.routes}
missing = sorted(required - paths)
if missing:
    raise SystemExit(f"missing routes: {missing}")
print(f"registered_routes={len(paths)}")
PY

run_logged "forbidden_routes" "no outbound-looking FastAPI route paths" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" - <<'PY'
from app.main import app

tokens = ["/send", "/waba/send", "/waba-manual-send", "/messages/send", "/meta/send", "/auto-reply"]
bad = []
for route in app.routes:
    path = route.path.lower()
    if any(token in path for token in tokens):
        bad.append(route.path)
if bad:
    raise SystemExit(f"forbidden route paths: {bad}")
print("send_routes=0")
PY

run_logged "make_test" "make test" make test
run_logged "pytest_property_core" "property_core pytest suite" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" -m pytest packages/property_core/tests -q
run_logged "pytest_api" "API pytest suite" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" -m pytest apps/api/app/tests -q
run_logged "frontend_typecheck" "frontend typecheck" npm --prefix apps/web run typecheck
run_logged "frontend_build" "frontend build" npm --prefix apps/web run build

migration_count=$(find apps/api/app/db/migrations/versions -maxdepth 1 -name '*.py' ! -name '__init__.py' | wc -l | tr -d ' ')
if [[ "$migration_count" -gt 0 ]]; then
  pass "migration files exist ($migration_count)"
  record_status "migration_files" "PASS" "$migration_count migration files"
else
  fail "migration files missing"
  record_status "migration_files" "FAIL" "no migration files"
fi

ALEMBIC_BIN="alembic"
if [[ -x "$ROOT_DIR/.venv/bin/alembic" ]]; then
  ALEMBIC_BIN="$ROOT_DIR/.venv/bin/alembic"
fi
run_logged "alembic_heads" "Alembic head check" bash -lc "cd apps/api && '$ALEMBIC_BIN' -c alembic.ini heads"

DB_STATUS="DB_UNAVAILABLE"
if env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" - >"$LOG_DIR/db_check.log" 2>&1 <<'PY'
try:
    from sqlalchemy import text
    from app.db.session import engine
    with engine.connect() as conn:
        conn.execute(text("select 1"))
except Exception as exc:
    print(f"DB_UNAVAILABLE: {exc.__class__.__name__}")
    raise SystemExit(2)
print("DB_VERIFIED")
PY
then
  pass "database connection verified"
  DB_STATUS="DB_VERIFIED"
  record_status "database" "PASS" "DB_VERIFIED"
else
  warn "database unavailable (see results/pilot_readiness/logs/db_check.log)"
  record_status "database" "DB_UNAVAILABLE" "Postgres/database connection not verified"
fi

SEED_STATUS="SEED_BLOCKED_DB_UNAVAILABLE"
if [[ "$DB_STATUS" == "DB_VERIFIED" ]]; then
  if run_logged "seed_demo" "seed demo data" make seed-demo; then
    SEED_STATUS="SEED_VERIFIED"
    record_status "seed" "PASS" "SEED_VERIFIED"
  else
    SEED_STATUS="SEED_FAILED"
    record_status "seed" "FAIL" "seed failed"
  fi
else
  warn "seed blocked because DB is unavailable"
  record_status "seed" "SEED_BLOCKED_DB_UNAVAILABLE" "DB unavailable"
fi

DOCKER_STATUS="DOCKER_MISSING"
if command -v docker >/dev/null 2>&1; then
  if run_logged "docker_compose_config" "docker compose config" docker compose config; then
    DOCKER_STATUS="DOCKER_COMPOSE_CONFIG_PASS"
    record_status "docker" "PASS" "$DOCKER_STATUS"
  else
    DOCKER_STATUS="DOCKER_COMPOSE_CONFIG_FAIL"
    record_status "docker" "FAIL" "$DOCKER_STATUS"
  fi
else
  warn "Docker missing"
  record_status "docker" "DOCKER_MISSING" "Docker command not found"
fi

BACKUP_RESTORE_STATUS="BACKUP_RESTORE_BLOCKED"
if [[ "$DB_STATUS" == "DB_VERIFIED" && "$SEED_STATUS" == "SEED_VERIFIED" && "$DOCKER_STATUS" == "DOCKER_COMPOSE_CONFIG_PASS" ]]; then
  if run_logged "postgres_smoke_check" "Postgres smoke check" ./scripts/postgres_smoke_check.sh \
    && run_logged "backup_postgres_demo" "Postgres demo backup" ./scripts/backup_postgres_demo.sh \
    && run_logged "restore_postgres_demo" "Postgres demo restore" ./scripts/restore_postgres_demo.sh \
    && run_logged "verify_postgres_restore" "Postgres restore verification" ./scripts/verify_postgres_restore.sh; then
    BACKUP_RESTORE_STATUS="BACKUP_RESTORE_VERIFIED"
    record_status "backup_restore" "PASS" "$BACKUP_RESTORE_STATUS"
  else
    BACKUP_RESTORE_STATUS="BACKUP_RESTORE_FAILED"
    record_status "backup_restore" "FAIL" "$BACKUP_RESTORE_STATUS"
  fi
else
  warn "backup/restore blocked until Docker, DB, and seed are verified"
  record_status "backup_restore" "BACKUP_RESTORE_BLOCKED" "requires Docker, DB, and seed"
fi

run_logged "old_uios_dependency_scan" "no old UIOS runtime dependency in apps/packages" bash -lc "! rg -n '/Users/hanschristavian/unified-income-os|unified-income-os' apps packages --glob '!**/__pycache__/**' --glob '!**/*.pyc' --glob '!apps/web/.next/**' --glob '!apps/web/node_modules/**'"

run_logged "secret_scan" "no obvious real secrets in repo" env "$PYTHON_BIN" - <<'PY'
from __future__ import annotations

import re
from pathlib import Path

root = Path.cwd()
excluded_parts = {".git", ".venv", "node_modules", ".next", "__pycache__", ".pytest_cache"}
patterns = [
    ("OPENAI_API_KEY", re.compile(r"OPENAI_API_KEY\s*=\s*sk-[A-Za-z0-9_-]{20,}")),
    ("ANTHROPIC_API_KEY", re.compile(r"ANTHROPIC_API_KEY\s*=\s*sk-ant-[A-Za-z0-9_-]{20,}")),
    ("META_ACCESS_TOKEN", re.compile(r"META_ACCESS_TOKEN\s*=\s*(?!changeme|example|placeholder|dummy|test)[A-Za-z0-9._-]{20,}", re.I)),
    ("WABA_ACCESS_TOKEN", re.compile(r"WABA_ACCESS_TOKEN\s*=\s*(?!changeme|example|placeholder|dummy|test)[A-Za-z0-9._-]{20,}", re.I)),
    ("DB_PASSWORD_URL", re.compile(r"postgres(?:ql)?(?:\+\w+)?://[^:\s]+:(?!uios_dev_password|password|changeme|example|placeholder|dev_password)[^@\s]{8,}@", re.I)),
]
findings: list[str] = []
for path in root.rglob("*"):
    if not path.is_file():
        continue
    if any(part in excluded_parts for part in path.parts):
        continue
    if path.name == ".env.example":
        continue
    try:
        if path.stat().st_size > 2_000_000:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    for label, pattern in patterns:
        if pattern.search(text):
            findings.append(f"{label}: {path.relative_to(root)}")
if findings:
    raise SystemExit("\n".join(findings))
print("secret_findings=0")
PY

verdict="NOT_READY"
if [[ "$FAIL_COUNT" -eq 0 ]]; then
  if [[ "$DB_STATUS" == "DB_VERIFIED" && "$SEED_STATUS" == "SEED_VERIFIED" && "$DOCKER_STATUS" == "DOCKER_COMPOSE_CONFIG_PASS" && "$BACKUP_RESTORE_STATUS" == "BACKUP_RESTORE_VERIFIED" ]]; then
    verdict="FRIENDLY_PILOT_READY"
  else
    verdict="INTERNAL_DEMO_READY"
  fi
fi

record_status "final_verdict" "$verdict" "current readiness verdict"

export VERDICT="$verdict"
export PASS_COUNT WARN_COUNT FAIL_COUNT STATUS_FILE BLOCKERS_FILE RESULTS_DIR
"$PYTHON_BIN" - <<'PY'
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

status_file = Path(os.environ["STATUS_FILE"])
blockers_file = Path(os.environ["BLOCKERS_FILE"])
results_dir = Path(os.environ["RESULTS_DIR"])
statuses = {}
for line in status_file.read_text(encoding="utf-8").splitlines():
    parts = line.split("\t", 2)
    if len(parts) == 3:
        statuses[parts[0]] = {"status": parts[1], "note": parts[2]}
blockers = [line for line in blockers_file.read_text(encoding="utf-8").splitlines() if line]
warnings = [
    item["status"]
    for item in statuses.values()
    if item["status"] in {"DB_UNAVAILABLE", "DOCKER_MISSING", "SEED_BLOCKED_DB_UNAVAILABLE", "BACKUP_RESTORE_BLOCKED"}
]
payload = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "verdict": os.environ["VERDICT"],
    "summary": {
        "pass_count": int(os.environ["PASS_COUNT"]),
        "warn_count": int(os.environ["WARN_COUNT"]),
        "fail_count": int(os.environ["FAIL_COUNT"]),
    },
    "statuses": statuses,
    "blockers": blockers,
    "environment_blockers": warnings,
    "next_recommended_slice": "Slice 12 — Staging Deployment Drill",
}
results_dir.mkdir(parents=True, exist_ok=True)
(results_dir / "latest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

lines = [
    "# Pilot Readiness Latest",
    "",
    f"- generated_at: `{payload['generated_at']}`",
    f"- verdict: `{payload['verdict']}`",
    f"- next recommended slice: {payload['next_recommended_slice']}",
    "",
    "## Status",
    "",
    "| Check | Status | Note |",
    "|---|---|---|",
]
for key, item in statuses.items():
    lines.append(f"| `{key}` | `{item['status']}` | {item['note']} |")
lines.extend(["", "## Blockers", ""])
if blockers:
    lines.extend(f"- {blocker}" for blocker in blockers)
else:
    lines.append("- No hard blockers.")
if warnings:
    lines.extend(["", "## Environment Blockers", ""])
    lines.extend(f"- `{warning}`" for warning in warnings)
(results_dir / "latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

report_lines = [
    "# Current Readiness Report",
    "",
    f"- generated_at: `{payload['generated_at']}`",
    f"- verdict: `{payload['verdict']}`",
    f"- next recommended slice: {payload['next_recommended_slice']}",
    "",
    "## Summary",
    "",
    f"- tests status: `{statuses.get('make_test', {}).get('status', 'UNKNOWN')}`",
    f"- property-core tests: `{statuses.get('pytest_property_core', {}).get('status', 'UNKNOWN')}`",
    f"- API tests: `{statuses.get('pytest_api', {}).get('status', 'UNKNOWN')}`",
    f"- frontend typecheck: `{statuses.get('frontend_typecheck', {}).get('status', 'UNKNOWN')}`",
    f"- frontend build: `{statuses.get('frontend_build', {}).get('status', 'UNKNOWN')}`",
    f"- docker status: `{statuses.get('docker', {}).get('status', 'UNKNOWN')}`",
    f"- DB status: `{statuses.get('database', {}).get('status', 'UNKNOWN')}`",
    f"- seed status: `{statuses.get('seed', {}).get('status', 'UNKNOWN')}`",
    f"- backup/restore status: `{statuses.get('backup_restore', {}).get('status', 'UNKNOWN')}`",
    f"- migration files: `{statuses.get('migration_files', {}).get('status', 'UNKNOWN')}`",
    f"- Alembic head check: `{statuses.get('alembic_heads', {}).get('status', 'UNKNOWN')}`",
    f"- send endpoint status: `{statuses.get('forbidden_routes', {}).get('status', 'UNKNOWN')}`",
    f"- secret scan status: `{statuses.get('secret_scan', {}).get('status', 'UNKNOWN')}`",
    f"- old UIOS dependency status: `{statuses.get('old_uios_dependency_scan', {}).get('status', 'UNKNOWN')}`",
    f"- docs status: `{statuses.get('docs', {}).get('status', 'UNKNOWN')}`",
    "",
    "## Detailed Checks",
    "",
    "| Check | Status | Note |",
    "|---|---|---|",
]
for key, item in statuses.items():
    report_lines.append(f"| `{key}` | `{item['status']}` | {item['note']} |")
report_lines.extend(["", "## Blockers", ""])
if blockers:
    report_lines.extend(f"- {blocker}" for blocker in blockers)
else:
    report_lines.append("- No hard blockers.")
if warnings:
    report_lines.extend(["", "## Environment Blockers", ""])
    report_lines.extend(f"- `{warning}`" for warning in warnings)
report_lines.extend(
    [
        "",
        "## Verdict Rationale",
        "",
        "`INTERNAL_DEMO_READY` means tests, frontend build, readiness docs, route safety, secret scan, and old-UIOS dependency scan passed, but Docker/Postgres/seed verification is still unavailable in this local environment.",
        "",
        "`FRIENDLY_PILOT_READY` remains blocked until Docker or an equivalent clean environment is available, the DB connection is verified, migrations run, and seed data is loaded against that DB.",
        "",
        "`PAID_BRANCH_PILOT_READY` is not claimed in this slice because backup/restore, support escalation, deployment/staging, and monitoring have not been verified.",
    ]
)
Path("docs/SLICE_8_READINESS_REPORT.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
PY

echo "Status summary:"
echo "- tests status: $(awk -F '\t' '$1=="make_test"{print $2}' "$STATUS_FILE")"
echo "- frontend typecheck status: $(awk -F '\t' '$1=="frontend_typecheck"{print $2}' "$STATUS_FILE")"
echo "- frontend build status: $(awk -F '\t' '$1=="frontend_build"{print $2}' "$STATUS_FILE")"
echo "- docker status: $(awk -F '\t' '$1=="docker"{print $2}' "$STATUS_FILE")"
echo "- db status: $(awk -F '\t' '$1=="database"{print $2}' "$STATUS_FILE")"
echo "- seed status: $(awk -F '\t' '$1=="seed"{print $2}' "$STATUS_FILE")"
echo "- backup/restore status: $(awk -F '\t' '$1=="backup_restore"{print $2}' "$STATUS_FILE")"
echo "- send-route status: $(awk -F '\t' '$1=="forbidden_routes"{print $2}' "$STATUS_FILE")"
echo "- secret status: $(awk -F '\t' '$1=="secret_scan"{print $2}' "$STATUS_FILE")"
echo "- old-UIOS dependency status: $(awk -F '\t' '$1=="old_uios_dependency_scan"{print $2}' "$STATUS_FILE")"
echo "Summary: PASS=$PASS_COUNT WARN=$WARN_COUNT FAIL=$FAIL_COUNT"
echo "Pilot readiness verdict: $verdict"
echo "Report: results/pilot_readiness/latest.json"
echo "Report: results/pilot_readiness/latest.md"
echo "Report: docs/SLICE_8_READINESS_REPORT.md"

if [[ "$verdict" == "NOT_READY" ]]; then
  exit 1
fi
exit 0
