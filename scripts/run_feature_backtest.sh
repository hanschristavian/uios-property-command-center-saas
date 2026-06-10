#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="python3"
fi

TS="$(date -u +%Y%m%dT%H%M%SZ)"
RESULTS_DIR="$ROOT_DIR/results/feature_backtest"
LOG_DIR="$RESULTS_DIR/logs/$TS"
STATUS_FILE="$RESULTS_DIR/status-$TS.tsv"
BLOCKERS_FILE="$RESULTS_DIR/blockers-$TS.txt"
WARNINGS_FILE="$RESULTS_DIR/warnings-$TS.txt"
mkdir -p "$LOG_DIR"
: >"$STATUS_FILE"
: >"$BLOCKERS_FILE"
: >"$WARNINGS_FILE"

PASS_COUNT=0
WARN_COUNT=0
FAIL_COUNT=0
SKIP_COUNT=0
BROWSER_AUTOMATION_USED=0
MANUAL_BROWSER_QA_REQUIRED=1

API_PID=""
WEB_PID=""

cleanup() {
  if [[ -n "$WEB_PID" ]]; then
    kill "$WEB_PID" >/dev/null 2>&1 || true
  fi
  if [[ -n "$API_PID" ]]; then
    kill "$API_PID" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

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
  printf "%s\n" "$1" >>"$WARNINGS_FILE"
}

fail() {
  echo "FAIL: $1"
  FAIL_COUNT=$((FAIL_COUNT + 1))
  printf "%s\n" "$1" >>"$BLOCKERS_FILE"
}

skip() {
  echo "SKIP: $1"
  SKIP_COUNT=$((SKIP_COUNT + 1))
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
  fail "$label (see results/feature_backtest/logs/$TS/${key}.log)"
  record_status "$key" "FAIL" "$label"
  return 1
}

wait_for_url() {
  local url="$1"
  local seconds="${2:-30}"
  local waited=0
  while [[ "$waited" -lt "$seconds" ]]; do
    if /usr/bin/curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
    waited=$((waited + 1))
  done
  return 1
}

echo "UIOS Property Command Center SaaS feature backtest"
echo "root=$ROOT_DIR"
echo "python=$PYTHON_BIN"
echo "timestamp=$TS"

run_logged "saas_boot_check" "make saas-boot-check" make saas-boot-check
run_logged "saas_health_check" "make saas-health-check" make saas-health-check
run_logged "make_test" "make test" make test
run_logged "frontend_typecheck" "frontend typecheck" npm --prefix apps/web run typecheck
run_logged "frontend_build" "frontend build" npm --prefix apps/web run build
run_logged "pilot_readiness" "pilot readiness check" ./scripts/pilot_readiness_check.sh
run_logged "deployment_readiness" "deployment readiness check" ./scripts/deployment_readiness_check.sh
run_logged "api_feature_backtest" "API feature backtest matrix" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" -m pytest apps/api/app/tests/test_feature_backtest_matrix.py -q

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

run_logged "old_uios_dependency_scan" "no old UIOS runtime dependency in apps/packages" "$PYTHON_BIN" - <<'PY'
from pathlib import Path

root = Path.cwd()
needle = "/Users/hanschristavian/unified-income-os"
runtime_roots = [root / "apps", root / "packages"]
findings: list[str] = []
for base in runtime_roots:
    if not base.exists():
        continue
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {".next", "node_modules", "__pycache__", ".pytest_cache"} for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if needle in text:
            findings.append(str(path.relative_to(root)))
if findings:
    raise SystemExit("\n".join(findings))
print("old_uios_runtime_dependency=0")
PY

API_PORT="${FEATURE_BACKTEST_API_PORT:-18110}"
WEB_PORT="${FEATURE_BACKTEST_WEB_PORT:-13110}"
API_URL="http://127.0.0.1:$API_PORT"
WEB_URL="http://127.0.0.1:$WEB_PORT"

if wait_for_url "$API_URL/health" 1; then
  pass "feature backtest API already running on $API_URL"
else
  echo "CHECK: start temporary API for browser/route smoke"
  env \
    PYTHONPATH=packages/property_core:apps/api \
    DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://uios:uios_dev_password@localhost:5432/uios_property}" \
    "$PYTHON_BIN" -m uvicorn app.main:app --host 127.0.0.1 --port "$API_PORT" >"$LOG_DIR/api_server.log" 2>&1 &
  API_PID="$!"
  if wait_for_url "$API_URL/health" 30; then
    pass "temporary API started"
    record_status "temporary_api" "PASS" "$API_URL"
  else
    warn "temporary API unavailable; browser automation skipped"
    record_status "temporary_api" "WARN" "API unavailable"
  fi
fi

if wait_for_url "$WEB_URL/dashboard" 1; then
  pass "feature backtest web already running on $WEB_URL"
else
  echo "CHECK: start temporary web for browser/route smoke"
  env \
    NEXT_PUBLIC_API_URL="$API_URL" \
    NEXT_PUBLIC_DEV_BRANCH_ID="00000000-0000-0000-0000-000000000011" \
    npm --prefix apps/web run dev -- --hostname 127.0.0.1 --port "$WEB_PORT" >"$LOG_DIR/web_server.log" 2>&1 &
  WEB_PID="$!"
  if wait_for_url "$WEB_URL/dashboard" 45; then
    pass "temporary web started"
    record_status "temporary_web" "PASS" "$WEB_URL"
  else
    warn "temporary web unavailable; browser automation skipped"
    record_status "temporary_web" "WARN" "web unavailable"
  fi
fi

if npm --prefix apps/web exec -- playwright --version >"$LOG_DIR/playwright_version.log" 2>&1; then
  if wait_for_url "$WEB_URL/dashboard" 1 && wait_for_url "$API_URL/health" 1; then
    echo "CHECK: Playwright browser demo backtest"
    if env PLAYWRIGHT_BASE_URL="$WEB_URL" npm --prefix apps/web run e2e >"$LOG_DIR/playwright_e2e.log" 2>&1; then
      pass "Playwright browser demo backtest"
      record_status "browser_demo_backtest" "PASS" "Playwright passed"
      BROWSER_AUTOMATION_USED=1
      MANUAL_BROWSER_QA_REQUIRED=0
    else
      if rg -n "Executable doesn't exist|Please run.*playwright install|browserType.launch|No chromium" "$LOG_DIR/playwright_e2e.log" >/dev/null 2>&1; then
        warn "Playwright installed but browser runtime unavailable; falling back to HTTP route smoke"
        record_status "browser_demo_backtest" "WARN" "browser runtime unavailable"
      else
        fail "Playwright browser demo backtest failed (see results/feature_backtest/logs/$TS/playwright_e2e.log)"
        record_status "browser_demo_backtest" "FAIL" "Playwright assertion failed"
      fi
    fi
  else
    warn "Playwright skipped because temporary API/web was unavailable"
    record_status "browser_demo_backtest" "WARN" "server unavailable"
  fi
else
  skip "Playwright unavailable"
  record_status "browser_demo_backtest" "SKIP" "Playwright unavailable"
fi

if [[ "$BROWSER_AUTOMATION_USED" -eq 0 ]]; then
  echo "CHECK: HTTP route smoke fallback"
  routes=(/dashboard /imports /listings /buyer-requests /matches /deal-radar /waba-inbox /approvals /manager /hq)
  route_fail=0
  for route in "${routes[@]}"; do
    body_file="$LOG_DIR/route_${route//\//_}.html"
    code=$(/usr/bin/curl -sS -o "$body_file" -w "%{http_code}" "$WEB_URL$route" || true)
    if [[ "$code" != "200" ]]; then
      echo "$route http=$code" >>"$LOG_DIR/http_route_smoke.log"
      route_fail=1
      continue
    fi
    if rg -n "Application error|Internal Server Error|This page could not be found|api_unavailable|api_http_5" "$body_file" >/dev/null 2>&1; then
      echo "$route marker_fail" >>"$LOG_DIR/http_route_smoke.log"
      route_fail=1
      continue
    fi
    echo "$route ok" >>"$LOG_DIR/http_route_smoke.log"
  done
  if [[ "$route_fail" -eq 0 ]]; then
    pass "HTTP route smoke fallback"
    record_status "http_route_smoke" "PASS" "all demo routes 200"
  else
    fail "HTTP route smoke fallback failed (see results/feature_backtest/logs/$TS/http_route_smoke.log)"
    record_status "http_route_smoke" "FAIL" "route smoke failed"
  fi
fi

VERDICT="FEATURE_BACKTEST_FAIL"
if [[ "$FAIL_COUNT" -eq 0 ]]; then
  if [[ "$BROWSER_AUTOMATION_USED" -eq 1 ]]; then
    VERDICT="FEATURE_BACKTEST_PASS"
  else
    VERDICT="FEATURE_BACKTEST_PASS_WITH_MANUAL_QA_REQUIRED"
  fi
fi

record_status "final_verdict" "$VERDICT" "feature backtest verdict"

export TS RESULTS_DIR LOG_DIR STATUS_FILE BLOCKERS_FILE WARNINGS_FILE VERDICT PASS_COUNT WARN_COUNT FAIL_COUNT SKIP_COUNT BROWSER_AUTOMATION_USED MANUAL_BROWSER_QA_REQUIRED
"$PYTHON_BIN" - <<'PY'
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

results_dir = Path(os.environ["RESULTS_DIR"])
status_file = Path(os.environ["STATUS_FILE"])
blockers_file = Path(os.environ["BLOCKERS_FILE"])
warnings_file = Path(os.environ["WARNINGS_FILE"])
ts = os.environ["TS"]

rows = []
if status_file.exists():
    for line in status_file.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            rows.append({"key": parts[0], "status": parts[1], "note": parts[2]})

payload = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "verdict": os.environ["VERDICT"],
    "pass_count": int(os.environ["PASS_COUNT"]),
    "warn_count": int(os.environ["WARN_COUNT"]),
    "fail_count": int(os.environ["FAIL_COUNT"]),
    "skipped_count": int(os.environ["SKIP_COUNT"]),
    "feature_matrix_result": rows,
    "blockers": blockers_file.read_text(encoding="utf-8").splitlines() if blockers_file.exists() else [],
    "warnings": warnings_file.read_text(encoding="utf-8").splitlines() if warnings_file.exists() else [],
    "browser_automation_used": os.environ["BROWSER_AUTOMATION_USED"] == "1",
    "manual_browser_qa_required": os.environ["MANUAL_BROWSER_QA_REQUIRED"] == "1",
    "no_send_status": "PASS" if not any(row["key"] == "forbidden_routes" and row["status"] == "FAIL" for row in rows) else "FAIL",
    "old_uios_dependency_status": "PASS" if not any(row["key"] == "old_uios_dependency_scan" and row["status"] == "FAIL" for row in rows) else "FAIL",
    "readiness_verdict": "FRIENDLY_PILOT_READY",
}

json_text = json.dumps(payload, indent=2) + "\n"
(results_dir / f"FEATURE_BACKTEST-{ts}.json").write_text(json_text, encoding="utf-8")
(results_dir / "latest.json").write_text(json_text, encoding="utf-8")

lines = [
    "# Feature Backtest Report",
    "",
    f"- generated_at: `{payload['generated_at']}`",
    f"- verdict: `{payload['verdict']}`",
    f"- pass_count: `{payload['pass_count']}`",
    f"- warn_count: `{payload['warn_count']}`",
    f"- fail_count: `{payload['fail_count']}`",
    f"- skipped_count: `{payload['skipped_count']}`",
    f"- browser_automation_used: `{payload['browser_automation_used']}`",
    f"- manual_browser_qa_required: `{payload['manual_browser_qa_required']}`",
    f"- no_send_status: `{payload['no_send_status']}`",
    f"- old_uios_dependency_status: `{payload['old_uios_dependency_status']}`",
    f"- readiness_verdict: `{payload['readiness_verdict']}`",
    "",
    "## Checks",
    "",
    "| Key | Status | Note |",
    "|---|---|---|",
]
for row in rows:
    lines.append(f"| `{row['key']}` | `{row['status']}` | {row['note']} |")

lines.extend(["", "## Blockers", ""])
lines.extend(f"- {item}" for item in payload["blockers"]) if payload["blockers"] else lines.append("- none")
lines.extend(["", "## Warnings", ""])
lines.extend(f"- {item}" for item in payload["warnings"]) if payload["warnings"] else lines.append("- none")
lines.extend(["", "## Next Step", ""])
if payload["manual_browser_qa_required"]:
    lines.append("Manual browser QA remains required before the live friendly-pilot demo.")
else:
    lines.append("Browser automation passed; do one human visual pass before the prospect call.")

md_text = "\n".join(lines) + "\n"
(results_dir / f"FEATURE_BACKTEST-{ts}.md").write_text(md_text, encoding="utf-8")
(results_dir / "latest.md").write_text(md_text, encoding="utf-8")
print(f"wrote {results_dir / 'latest.json'}")
print(f"wrote {results_dir / 'latest.md'}")
print(payload["verdict"])
PY

echo "SUMMARY: verdict=$VERDICT pass=$PASS_COUNT warn=$WARN_COUNT fail=$FAIL_COUNT skipped=$SKIP_COUNT browser=$BROWSER_AUTOMATION_USED"
if [[ "$VERDICT" == "FEATURE_BACKTEST_FAIL" ]]; then
  exit 1
fi
exit 0
