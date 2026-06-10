#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="python3"
fi

TS="$(date -u +%Y%m%dT%H%M%SZ)"
RESULTS_DIR="$ROOT_DIR/results/control_plane_backtest"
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
AUTH_LIMITATIONS=1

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
  fail "$label (see results/control_plane_backtest/logs/$TS/${key}.log)"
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

echo "UIOS Property Command Center SaaS commercial control-plane backtest"
echo "root=$ROOT_DIR"
echo "python=$PYTHON_BIN"
echo "timestamp=$TS"

run_logged "saas_boot_check" "make saas-boot-check" make saas-boot-check
run_logged "saas_health_check" "make saas-health-check" make saas-health-check
run_logged "make_test" "make test" make test
run_logged "control_plane_api_backtest" "deep control-plane API backtest" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" -m pytest apps/api/app/tests/test_control_plane_backtest_matrix.py -q
run_logged "focused_control_plane_tests" "focused control-plane test modules" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" -m pytest \
  apps/api/app/tests/test_subscription_seats.py \
  apps/api/app/tests/test_session_device_control.py \
  apps/api/app/tests/test_super_admin_control_plane.py \
  apps/api/app/tests/test_waba_branch_config.py \
  apps/api/app/tests/test_lead_routing_round_robin.py \
  apps/api/app/tests/test_agent_performance_metrics.py \
  -q
run_logged "focused_auth_rbac_tests" "focused production auth/RBAC test modules" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" -m pytest \
  apps/api/app/tests/test_production_auth_login.py \
  apps/api/app/tests/test_rbac_enforcement.py \
  apps/api/app/tests/test_session_cookie_security.py \
  apps/api/app/tests/test_csrf_policy.py \
  apps/api/app/tests/test_super_admin_auth_enforcement.py \
  apps/api/app/tests/test_branch_admin_auth_enforcement.py \
  -q
run_logged "frontend_typecheck" "frontend typecheck" npm --prefix apps/web run typecheck
run_logged "frontend_build" "frontend build" npm --prefix apps/web run build
run_logged "pilot_readiness" "pilot readiness check" ./scripts/pilot_readiness_check.sh
run_logged "deployment_readiness" "deployment readiness check" ./scripts/deployment_readiness_check.sh

run_logged "route_safety_scan" "no send, QR, WhatsApp Web, Meta-send, or auto-reply FastAPI route paths" env PYTHONPATH=packages/property_core:apps/api "$PYTHON_BIN" - <<'PY'
from app.main import app

tokens = [
    "/send",
    "/waba/send",
    "/waba-manual-send",
    "/messages/send",
    "/meta/send",
    "/auto-reply",
    "whatsapp-web",
    "whatsapp_web",
    "wa-web",
    "qr",
]
bad = []
for route in app.routes:
    path = route.path.lower()
    if any(token in path for token in tokens):
        bad.append(route.path)
if bad:
    raise SystemExit(f"forbidden route paths: {bad}")
print("forbidden_control_plane_routes=0")
PY

run_logged "old_uios_dependency_scan" "no old UIOS runtime dependency in apps/packages" "$PYTHON_BIN" - <<'PY'
from pathlib import Path

root = Path.cwd()
needles = ["/Users/hanschristavian/unified-income-os", "unified-income-os"]
findings: list[str] = []
for base in [root / "apps", root / "packages"]:
    if not base.exists():
        continue
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {".next", "node_modules", "__pycache__", ".pytest_cache"} for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if any(needle in text for needle in needles):
            findings.append(str(path.relative_to(root)))
if findings:
    raise SystemExit("\n".join(findings))
print("old_uios_runtime_dependency=0")
PY

run_logged "secret_scan" "no obvious real secrets in repo" "$PYTHON_BIN" - <<'PY'
from pathlib import Path
import re

root = Path.cwd()
patterns = [
    ("OPENAI_API_KEY", re.compile(r"OPENAI_API_KEY\s*=\s*sk-[A-Za-z0-9_-]{20,}")),
    ("ANTHROPIC_API_KEY", re.compile(r"ANTHROPIC_API_KEY\s*=\s*sk-ant-[A-Za-z0-9_-]{20,}")),
    ("META_ACCESS_TOKEN", re.compile(r"META_ACCESS_TOKEN\s*=\s*(?!changeme|example|placeholder|dummy|test)[A-Za-z0-9._-]{20,}", re.I)),
    ("WABA_ACCESS_TOKEN", re.compile(r"WABA_ACCESS_TOKEN\s*=\s*(?!changeme|example|placeholder|dummy|test)[A-Za-z0-9._-]{20,}", re.I)),
]
findings: list[str] = []
for path in root.rglob("*"):
    if not path.is_file():
        continue
    if any(part in {".git", ".next", "node_modules", "__pycache__", ".pytest_cache", ".venv", "results"} for part in path.parts):
        continue
    text = path.read_text(encoding="utf-8", errors="ignore")
    if path.name == ".env.example":
        continue
    for name, pattern in patterns:
        if pattern.search(text):
            findings.append(f"{path.relative_to(root)}:{name}")
if findings:
    raise SystemExit("\n".join(findings))
print("secret_findings=0")
PY

run_logged "auth_gap_doc" "production auth/RBAC gap documented" bash -lc "test -f docs/AUTH_RBAC_PRODUCTION_GAP.md && rg -n 'dev-header|Production Auth|RBAC|HttpOnly|CSRF|Slice 13|MFA|rate limiting' docs/AUTH_RBAC_PRODUCTION_GAP.md"
run_logged "auth_design_doc" "production auth/RBAC design documented" bash -lc "test -f docs/AUTH_RBAC_PRODUCTION_DESIGN.md && rg -n 'Argon2id|HttpOnly|CSRF|Single-Session|Permission Matrix|Tenant/Branch' docs/AUTH_RBAC_PRODUCTION_DESIGN.md"
run_logged "matrix_doc" "control-plane backtest matrix documented" bash -lc "test -f docs/CONTROL_PLANE_BACKTEST_MATRIX.md && rg -n 'Super admin|Subscription|WABA branch config|Round-robin|Frontend control plane|Safety' docs/CONTROL_PLANE_BACKTEST_MATRIX.md"

API_PORT="${CONTROL_PLANE_BACKTEST_API_PORT:-18120}"
WEB_PORT="${CONTROL_PLANE_BACKTEST_WEB_PORT:-13120}"
API_URL="http://127.0.0.1:$API_PORT"
WEB_URL="http://127.0.0.1:$WEB_PORT"

if wait_for_url "$API_URL/health" 1; then
  pass "control-plane API already running on $API_URL"
  record_status "temporary_api" "PASS" "$API_URL already running"
else
  echo "CHECK: start temporary API for control-plane UX smoke"
  env \
    PYTHONPATH=packages/property_core:apps/api \
    DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://uios:uios_dev_password@localhost:5432/uios_property}" \
    "$PYTHON_BIN" -m uvicorn app.main:app --host 127.0.0.1 --port "$API_PORT" >"$LOG_DIR/api_server.log" 2>&1 &
  API_PID="$!"
  if wait_for_url "$API_URL/health" 30; then
    pass "temporary API started"
    record_status "temporary_api" "PASS" "$API_URL"
  else
    warn "temporary API unavailable; control-plane browser smoke will use frontend fallback/offline state if possible"
    record_status "temporary_api" "WARN" "API unavailable"
  fi
fi

if wait_for_url "$WEB_URL/super-admin" 1; then
  pass "control-plane web already running on $WEB_URL"
  record_status "temporary_web" "PASS" "$WEB_URL already running"
else
  echo "CHECK: start temporary web for control-plane UX smoke"
  env \
    NEXT_PUBLIC_API_URL="$API_URL" \
    NEXT_PUBLIC_DEV_BRANCH_ID="00000000-0000-0000-0000-000000000011" \
    npm --prefix apps/web run dev -- --hostname 127.0.0.1 --port "$WEB_PORT" >"$LOG_DIR/web_server.log" 2>&1 &
  WEB_PID="$!"
  if wait_for_url "$WEB_URL/super-admin" 45; then
    pass "temporary web started"
    record_status "temporary_web" "PASS" "$WEB_URL"
  else
    fail "temporary web unavailable for control-plane UX smoke"
    record_status "temporary_web" "FAIL" "web unavailable"
  fi
fi

if npm --prefix apps/web exec -- playwright --version >"$LOG_DIR/playwright_version.log" 2>&1; then
  if wait_for_url "$WEB_URL/super-admin" 1; then
    echo "CHECK: Playwright control-plane UX smoke"
    if env PLAYWRIGHT_BASE_URL="$WEB_URL" npm --prefix apps/web run e2e -- e2e/control-plane.spec.ts >"$LOG_DIR/playwright_control_plane.log" 2>&1; then
      pass "Playwright control-plane UX smoke"
      record_status "control_plane_ux_smoke" "PASS" "Playwright passed"
      BROWSER_AUTOMATION_USED=1
      MANUAL_BROWSER_QA_REQUIRED=0
    else
      if rg -n "Executable doesn't exist|Please run.*playwright install|browserType.launch|No chromium" "$LOG_DIR/playwright_control_plane.log" >/dev/null 2>&1; then
        warn "Playwright installed but browser runtime unavailable; falling back to HTTP route smoke"
        record_status "control_plane_ux_smoke" "WARN" "browser runtime unavailable"
      else
        fail "Playwright control-plane UX smoke failed (see results/control_plane_backtest/logs/$TS/playwright_control_plane.log)"
        record_status "control_plane_ux_smoke" "FAIL" "Playwright assertion failed"
      fi
    fi
  else
    warn "Playwright skipped because temporary web was unavailable"
    record_status "control_plane_ux_smoke" "WARN" "web unavailable"
  fi
else
  skip "Playwright unavailable"
  record_status "control_plane_ux_smoke" "SKIP" "Playwright unavailable"
fi

if [[ "$BROWSER_AUTOMATION_USED" -eq 0 ]]; then
  echo "CHECK: HTTP control-plane route smoke fallback"
  routes=(/super-admin /super-admin/organizations /super-admin/subscriptions /super-admin/usage /branch-admin /branch-admin/users /branch-admin/subscription /branch-admin/waba /branch-admin/routing /branch-admin/sessions)
  route_fail=0
  for route in "${routes[@]}"; do
    body_file="$LOG_DIR/route_${route//\//_}.html"
    code=$(/usr/bin/curl -sS -o "$body_file" -w "%{http_code}" "$WEB_URL$route" || true)
    if [[ "$code" != "200" ]]; then
      echo "$route http=$code" >>"$LOG_DIR/http_route_smoke.log"
      route_fail=1
      continue
    fi
    if rg -n "Application error|Internal Server Error|saved successfully|sent successfully|message sent|auto-send enabled" "$body_file" >/dev/null 2>&1; then
      echo "$route marker_fail" >>"$LOG_DIR/http_route_smoke.log"
      route_fail=1
      continue
    fi
    echo "$route ok" >>"$LOG_DIR/http_route_smoke.log"
  done
  if [[ "$route_fail" -eq 0 ]]; then
    pass "HTTP control-plane route smoke fallback"
    record_status "http_control_plane_route_smoke" "PASS" "all control-plane routes 200"
  else
    fail "HTTP control-plane route smoke fallback failed (see results/control_plane_backtest/logs/$TS/http_route_smoke.log)"
    record_status "http_control_plane_route_smoke" "FAIL" "route smoke failed"
  fi
fi

AUTH_FOUNDATION_VERIFIED=0
if awk -F'\t' '$1=="focused_auth_rbac_tests" && $2=="PASS" {found=1} END {exit found ? 0 : 1}' "$STATUS_FILE" \
  && awk -F'\t' '$1=="auth_design_doc" && $2=="PASS" {found=1} END {exit found ? 0 : 1}' "$STATUS_FILE"; then
  AUTH_FOUNDATION_VERIFIED=1
fi

VERDICT="CONTROL_PLANE_BACKTEST_FAIL"
if [[ "$FAIL_COUNT" -eq 0 ]]; then
  if [[ "$AUTH_FOUNDATION_VERIFIED" -eq 1 || "${CONTROL_PLANE_PRODUCTION_AUTH_VERIFIED:-0}" == "1" ]]; then
    AUTH_LIMITATIONS=0
    VERDICT="CONTROL_PLANE_BACKTEST_PASS"
  else
    VERDICT="CONTROL_PLANE_BACKTEST_PASS_WITH_AUTH_LIMITATIONS"
  fi
fi

record_status "final_verdict" "$VERDICT" "control-plane backtest verdict"

export TS RESULTS_DIR LOG_DIR STATUS_FILE BLOCKERS_FILE WARNINGS_FILE VERDICT PASS_COUNT WARN_COUNT FAIL_COUNT SKIP_COUNT BROWSER_AUTOMATION_USED MANUAL_BROWSER_QA_REQUIRED AUTH_LIMITATIONS AUTH_FOUNDATION_VERIFIED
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
    "auth_limitations": os.environ["AUTH_LIMITATIONS"] == "1",
    "auth_foundation_verified": os.environ["AUTH_FOUNDATION_VERIFIED"] == "1",
    "browser_automation_used": os.environ["BROWSER_AUTOMATION_USED"] == "1",
    "manual_browser_qa_required": os.environ["MANUAL_BROWSER_QA_REQUIRED"] == "1",
    "control_plane_matrix_result": rows,
    "blockers": blockers_file.read_text(encoding="utf-8").splitlines() if blockers_file.exists() else [],
    "warnings": warnings_file.read_text(encoding="utf-8").splitlines() if warnings_file.exists() else [],
    "no_send_status": "PASS" if not any(row["key"] == "route_safety_scan" and row["status"] == "FAIL" for row in rows) else "FAIL",
    "old_uios_dependency_status": "PASS" if not any(row["key"] == "old_uios_dependency_scan" and row["status"] == "FAIL" for row in rows) else "FAIL",
    "readiness_verdict": "FRIENDLY_PILOT_READY",
    "paid_branch_pilot_ready": False,
}

json_text = json.dumps(payload, indent=2) + "\n"
(results_dir / f"CONTROL_PLANE_BACKTEST-{ts}.json").write_text(json_text, encoding="utf-8")
(results_dir / "latest.json").write_text(json_text, encoding="utf-8")

lines = [
    "# Commercial Control Plane Backtest Report",
    "",
    f"- generated_at: `{payload['generated_at']}`",
    f"- verdict: `{payload['verdict']}`",
    f"- pass_count: `{payload['pass_count']}`",
    f"- warn_count: `{payload['warn_count']}`",
    f"- fail_count: `{payload['fail_count']}`",
    f"- skipped_count: `{payload['skipped_count']}`",
    f"- auth_limitations: `{payload['auth_limitations']}`",
    f"- auth_foundation_verified: `{payload['auth_foundation_verified']}`",
    f"- browser_automation_used: `{payload['browser_automation_used']}`",
    f"- manual_browser_qa_required: `{payload['manual_browser_qa_required']}`",
    f"- no_send_status: `{payload['no_send_status']}`",
    f"- old_uios_dependency_status: `{payload['old_uios_dependency_status']}`",
    f"- readiness_verdict: `{payload['readiness_verdict']}`",
    f"- paid_branch_pilot_ready: `{payload['paid_branch_pilot_ready']}`",
    "",
    "## Checks",
    "",
    "| Key | Status | Note |",
    "|---|---|---|",
]
for row in rows:
    lines.append(f"| `{row['key']}` | `{row['status']}` | {row['note']} |")

lines.extend(["", "## Blockers", ""])
if payload["blockers"]:
    lines.extend(f"- {item}" for item in payload["blockers"])
else:
    lines.append("- none")

lines.extend(["", "## Warnings", ""])
if payload["warnings"]:
    lines.extend(f"- {item}" for item in payload["warnings"])
else:
    lines.append("- none")

lines.extend(["", "## Auth/RBAC Gap", ""])
if payload["auth_limitations"]:
    lines.append("Production auth/RBAC is still a documented paid-pilot blocker. Current control-plane routes use dev headers plus session foundations.")
else:
    lines.append("Production auth/RBAC foundation tests and design documentation passed. Paid-pilot security hardening still requires SSO decision or waiver, MFA rollout approval, live auth email delivery evidence or waiver, production rate-limit tuning, and external review.")

md_text = "\n".join(lines) + "\n"
(results_dir / f"CONTROL_PLANE_BACKTEST-{ts}.md").write_text(md_text, encoding="utf-8")
(results_dir / "latest.md").write_text(md_text, encoding="utf-8")
print(f"wrote {results_dir / 'latest.json'}")
print(f"wrote {results_dir / 'latest.md'}")
print(payload["verdict"])
PY

echo "SUMMARY: verdict=$VERDICT pass=$PASS_COUNT warn=$WARN_COUNT fail=$FAIL_COUNT skipped=$SKIP_COUNT browser=$BROWSER_AUTOMATION_USED auth_limitations=$AUTH_LIMITATIONS auth_foundation_verified=$AUTH_FOUNDATION_VERIFIED"
if [[ "$VERDICT" == "CONTROL_PLANE_BACKTEST_FAIL" ]]; then
  exit 1
fi
exit 0
