#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="python3"
fi

RESULTS_DIR="$ROOT_DIR/results/deployment_readiness"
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
  fail "$label (see results/deployment_readiness/logs/${key}.log)"
  record_status "$key" "FAIL" "$label"
  return 1
}

echo "UIOS Property Command Center SaaS deployment readiness check"
echo "root=$ROOT_DIR"
echo "python=$PYTHON_BIN"

required_docs=(
  "docs/DEPLOYMENT_STAGING_PLAN.md"
  "docs/MONITORING_AND_LOGGING_PLAN.md"
  "docs/SUPPORT_AND_ESCALATION_PLAN.md"
  "docs/PAID_BRANCH_PILOT_GATE.md"
  "docs/CURRENT_MVP_STATUS.md"
  "docs/READINESS_VERDICT_POLICY.md"
  "docs/12_OPERATIONS_RUNBOOK.md"
  "README.md"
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
  record_status "docs" "PASS" "required deployment docs present"
else
  record_status "docs" "FAIL" "required deployment docs missing"
fi

if rg -n "image:\s*postgres:16-bookworm" docker-compose.yml >/dev/null && rg -n "image:\s*redis:7-alpine" docker-compose.yml >/dev/null; then
  pass "Docker image policy pinned"
  record_status "docker_image_policy" "PASS" "postgres:16-bookworm and redis:7-alpine"
else
  fail "Docker image policy is not pinned to verified tags"
  record_status "docker_image_policy" "FAIL" "expected postgres:16-bookworm and redis:7-alpine"
fi

run_logged "docker_compose_config" "docker compose config" docker compose config

DB_STATUS="DB_UNAVAILABLE"
if env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" - >"$LOG_DIR/db_check.log" 2>&1 <<'PY'
from sqlalchemy import text
from app.db.session import engine
try:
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
  fail "database unavailable (see results/deployment_readiness/logs/db_check.log)"
  record_status "database" "FAIL" "DB_UNAVAILABLE"
fi

ALEMBIC_BIN="$ROOT_DIR/.venv/bin/alembic"
if [[ ! -x "$ALEMBIC_BIN" ]]; then
  ALEMBIC_BIN="alembic"
fi
run_logged "alembic_current" "Alembic current is available" bash -lc "cd apps/api && PYTHONPATH=../../packages/property_core:.. '$ALEMBIC_BIN' -c alembic.ini current"
if grep -q "(head)" "$LOG_DIR/alembic_current.log"; then
  pass "Alembic current is at head"
  record_status "migration_current" "PASS" "current revision at head"
else
  fail "Alembic current is not at head"
  record_status "migration_current" "FAIL" "current revision not at head"
fi

if [[ "$DB_STATUS" == "DB_VERIFIED" ]]; then
  run_logged "seed_demo" "seed demo data" make seed-demo
  run_logged "postgres_smoke_check" "Postgres smoke check" ./scripts/postgres_smoke_check.sh
  run_logged "backup_postgres_demo" "Postgres demo backup" ./scripts/backup_postgres_demo.sh
  run_logged "restore_postgres_demo" "Postgres demo restore" ./scripts/restore_postgres_demo.sh
  run_logged "verify_postgres_restore" "Postgres restore verification" ./scripts/verify_postgres_restore.sh
else
  fail "seed/backup/restore blocked because DB is unavailable"
  record_status "seed_backup_restore" "FAIL" "DB unavailable"
fi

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

PAID_GATE_STATUS="BLOCKED_FOR_PAID_BRANCH_PILOT"
if rg -n 'Current gate status:\s*`?PAID_BRANCH_PILOT_READY`?' docs/PAID_BRANCH_PILOT_GATE.md >/dev/null; then
  PAID_GATE_STATUS="PAID_BRANCH_PILOT_READY"
else
  pass "paid pilot gate remains blocked"
  record_status "paid_pilot_gate" "PASS" "$PAID_GATE_STATUS"
fi

verdict="NOT_READY"
if [[ "$FAIL_COUNT" -eq 0 ]]; then
  if [[ "$PAID_GATE_STATUS" == "PAID_BRANCH_PILOT_READY" ]]; then
    verdict="PAID_BRANCH_PILOT_READY"
  else
    verdict="FRIENDLY_PILOT_READY"
  fi
fi

record_status "final_verdict" "$verdict" "deployment readiness verdict"

export VERDICT="$verdict"
export PASS_COUNT WARN_COUNT FAIL_COUNT STATUS_FILE BLOCKERS_FILE RESULTS_DIR PAID_GATE_STATUS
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
payload = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "verdict": os.environ["VERDICT"],
    "paid_gate_status": os.environ["PAID_GATE_STATUS"],
    "summary": {
        "pass_count": int(os.environ["PASS_COUNT"]),
        "warn_count": int(os.environ["WARN_COUNT"]),
        "fail_count": int(os.environ["FAIL_COUNT"]),
    },
    "statuses": statuses,
    "blockers": blockers,
    "next_recommended_slice": "Slice 14 — Staging Deployment Drill",
}
results_dir.mkdir(parents=True, exist_ok=True)
(results_dir / "latest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
lines = [
    "# Deployment Readiness Latest",
    "",
    f"- generated_at: `{payload['generated_at']}`",
    f"- verdict: `{payload['verdict']}`",
    f"- paid_gate_status: `{payload['paid_gate_status']}`",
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
    lines.append("- No hard blockers for friendly pilot deployment readiness.")
(results_dir / "latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
PY

echo "Status summary:"
echo "- docker image policy: $(awk -F '\t' '$1=="docker_image_policy"{print $2}' "$STATUS_FILE")"
echo "- docker compose config: $(awk -F '\t' '$1=="docker_compose_config"{print $2}' "$STATUS_FILE")"
echo "- db status: $(awk -F '\t' '$1=="database"{print $2}' "$STATUS_FILE")"
echo "- migration status: $(awk -F '\t' '$1=="migration_current"{print $2}' "$STATUS_FILE")"
echo "- seed status: $(awk -F '\t' '$1=="seed_demo"{print $2}' "$STATUS_FILE")"
echo "- backup/restore status: $(awk -F '\t' '$1=="verify_postgres_restore"{print $2}' "$STATUS_FILE")"
echo "- send-route status: $(awk -F '\t' '$1=="forbidden_routes"{print $2}' "$STATUS_FILE")"
echo "- secret status: $(awk -F '\t' '$1=="secret_scan"{print $2}' "$STATUS_FILE")"
echo "- paid gate status: $PAID_GATE_STATUS"
echo "Summary: PASS=$PASS_COUNT WARN=$WARN_COUNT FAIL=$FAIL_COUNT"
echo "Deployment readiness verdict: $verdict"
echo "Report: results/deployment_readiness/latest.json"
echo "Report: results/deployment_readiness/latest.md"

if [[ "$verdict" == "NOT_READY" ]]; then
  exit 1
fi
exit 0
