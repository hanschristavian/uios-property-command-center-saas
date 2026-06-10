#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR" || exit 1

RESULT_DIR="results/docker_build"
LOG_DIR="$RESULT_DIR/logs"
STATUS_FILE="$RESULT_DIR/status.tsv"
mkdir -p "$LOG_DIR"
: > "$STATUS_FILE"

GENERATED_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

record() {
  local name="$1"
  local status="$2"
  local detail="$3"
  printf "%s\t%s\t%s\n" "$name" "$status" "$detail" >> "$STATUS_FILE"
}

run_logged() {
  local name="$1"
  local detail="$2"
  shift 2
  local log_file="$LOG_DIR/${name}.log"
  if "$@" >"$log_file" 2>&1; then
    record "$name" "PASS" "$detail"
    return 0
  fi
  record "$name" "FAIL" "$detail; see $log_file"
  return 1
}

run_optional_logged() {
  local name="$1"
  local detail="$2"
  shift 2
  local log_file="$LOG_DIR/${name}.log"
  if "$@" >"$log_file" 2>&1; then
    record "$name" "PASS" "$detail"
    return 0
  fi
  record "$name" "WARN" "$detail; see $log_file"
  return 0
}

docker --version >"$LOG_DIR/docker_version.log" 2>&1
if [ $? -eq 0 ]; then
  record "docker_version" "PASS" "$(cat "$LOG_DIR/docker_version.log")"
else
  record "docker_version" "FAIL" "docker CLI unavailable"
fi

docker compose version >"$LOG_DIR/docker_compose_version.log" 2>&1
if [ $? -eq 0 ]; then
  record "docker_compose_version" "PASS" "$(cat "$LOG_DIR/docker_compose_version.log")"
else
  record "docker_compose_version" "FAIL" "docker compose unavailable"
fi

# Validate compose without writing a full rendered config to disk; rendered
# configs can contain local environment values.
run_logged "compose_config" "docker compose config validates" docker compose config --quiet

{
  printf "api=%s\n" "$(awk '/^FROM / {print $2; exit}' infra/docker/api.Dockerfile)"
  printf "worker=%s\n" "$(awk '/^FROM / {print $2; exit}' infra/docker/worker.Dockerfile)"
  printf "web=%s\n" "$(awk '/^FROM / {print $2; exit}' infra/docker/web.Dockerfile)"
  printf "postgres=%s\n" "$(awk '/image: postgres/ {print $2; exit}' docker-compose.yml)"
  printf "redis=%s\n" "$(awk '/image: redis/ {print $2; exit}' docker-compose.yml)"
} >"$LOG_DIR/image_policy.txt"
record "image_policy" "PASS" "$(tr '\n' ' ' < "$LOG_DIR/image_policy.txt" | sed 's/[[:space:]]*$//')"

run_logged "build_api" "docker compose build --no-cache api" docker compose build --no-cache api
run_logged "build_worker" "docker compose build --no-cache worker" docker compose build --no-cache worker
run_logged "build_web" "docker compose build --no-cache web" docker compose build --no-cache web

run_optional_logged "compose_up_postgres_redis" "docker compose up -d postgres redis; does not reset volumes" docker compose up -d postgres redis
run_optional_logged "postgres_health" "postgres pg_isready through compose exec" docker compose exec -T postgres pg_isready -U uios -d uios_property
run_optional_logged "redis_health" "redis-cli ping through compose exec" docker compose exec -T redis redis-cli ping

PYTHON_BIN=".venv/bin/python"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

"$PYTHON_BIN" - "$RESULT_DIR" "$STATUS_FILE" "$LOG_DIR" "$GENERATED_AT" <<'PY'
from __future__ import annotations

import json
import pathlib
import sys

result_dir = pathlib.Path(sys.argv[1])
status_file = pathlib.Path(sys.argv[2])
log_dir = pathlib.Path(sys.argv[3])
generated_at = sys.argv[4]

rows = []
for line in status_file.read_text().splitlines():
    name, status, detail = line.split("\t", 2)
    rows.append({"name": name, "status": status, "detail": detail})

fail_count = sum(row["status"] == "FAIL" for row in rows)
warn_count = sum(row["status"] == "WARN" for row in rows)
pass_count = sum(row["status"] == "PASS" for row in rows)

if fail_count:
    verdict = "DOCKER_BUILD_FAIL"
elif warn_count:
    verdict = "DOCKER_BUILD_PASS_WITH_WARNINGS"
else:
    verdict = "DOCKER_BUILD_PASS"

context_lines = []
for log_path in sorted(log_dir.glob("build_*.log")):
    for line in log_path.read_text(errors="replace").splitlines():
        lower = line.lower()
        if "transferring context:" in lower or "load build context" in lower:
            context_lines.append({"log": str(log_path), "line": line.strip()})

image_policy = (log_dir / "image_policy.txt").read_text().splitlines()
payload = {
    "generated_at": generated_at,
    "verdict": verdict,
    "pass_count": pass_count,
    "warn_count": warn_count,
    "fail_count": fail_count,
    "image_policy": image_policy,
    "checks": rows,
    "build_context_evidence": context_lines,
    "logs": str(log_dir),
    "volume_reset": False,
}

result_dir.mkdir(parents=True, exist_ok=True)
(result_dir / "latest.json").write_text(json.dumps(payload, indent=2) + "\n")

md_lines = [
    "# Docker Build Health Check",
    "",
    f"- generated_at: `{generated_at}`",
    f"- verdict: `{verdict}`",
    f"- pass: `{pass_count}`",
    f"- warn: `{warn_count}`",
    f"- fail: `{fail_count}`",
    "- volume reset: `false`",
    "",
    "## Image Policy",
    "",
]
md_lines.extend(f"- `{line}`" for line in image_policy)
md_lines.extend(["", "## Checks", "", "| Check | Status | Detail |", "|---|---|---|"])
for row in rows:
    detail = row["detail"].replace("|", "\\|")
    md_lines.append(f"| `{row['name']}` | `{row['status']}` | {detail} |")

md_lines.extend(["", "## Build Context Evidence", ""])
if context_lines:
    for item in context_lines:
        md_lines.append(f"- `{item['log']}`: `{item['line']}`")
else:
    md_lines.append("- No build-context transfer line was captured in compose build logs.")

md_lines.extend(
    [
        "",
        "## Safety",
        "",
        "- This script does not prune images.",
        "- This script does not prune or remove volumes.",
        "- This script does not reset Postgres data.",
        "- Compose config is validated with `--quiet` to avoid storing rendered env values.",
    ]
)
(result_dir / "latest.md").write_text("\n".join(md_lines) + "\n")

print(f"verdict={verdict} pass={pass_count} warn={warn_count} fail={fail_count}")
sys.exit(1 if fail_count else 0)
PY
