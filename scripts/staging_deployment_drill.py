#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results" / "staging_deployment_drill"
DEFAULT_OUTPUT = RESULTS_DIR / "latest.json"
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"
FORBIDDEN_ROUTE_TOKENS = {
    "/send",
    "/waba/send",
    "/waba-manual-send",
    "/messages/send",
    "/meta/send",
    "/auto-reply",
}
REQUIRED_DOCS = {
    "README.md",
    "docs/DEPLOYMENT_STAGING_PLAN.md",
    "docs/MONITORING_AND_LOGGING_PLAN.md",
    "docs/SUPPORT_AND_ESCALATION_PLAN.md",
    "docs/PAID_BRANCH_PILOT_GATE.md",
    "docs/12_OPERATIONS_RUNBOOK.md",
}
REQUIRED_STAGING_ENV_KEYS = {
    "APP_ENV",
    "APP_VERSION",
    "DATABASE_URL",
    "REDIS_URL",
    "NEXT_PUBLIC_API_URL",
    "WABA_OUTBOUND_ENABLED",
}


def _venv_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{ROOT / 'packages' / 'property_core'}:{ROOT / 'apps' / 'api'}"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if extra:
        env.update(extra)
    return env


def _run_python(code: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(VENV_PYTHON), "-c", code],
        cwd=ROOT,
        env=_venv_env(extra_env),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def _http_get(url: str, timeout: float = 8.0) -> tuple[bool, str]:
    try:
        request = Request(url, headers={"User-Agent": "uios-saas-staging-drill/1.0"})
        with urlopen(request, timeout=timeout) as response:
            body = response.read(4096).decode("utf-8", errors="replace")
            return 200 <= response.status < 400, f"HTTP {response.status}; {body[:180].replace(chr(10), ' ')}"
    except URLError as exc:
        return False, f"HTTP_UNAVAILABLE: {exc.reason}"
    except Exception as exc:  # pragma: no cover - defensive CLI behavior
        return False, f"HTTP_ERROR: {exc.__class__.__name__}"


def _status(items: dict[str, dict[str, str]], key: str, status: str, note: str) -> None:
    items[key] = {"status": status, "note": note}


def _secret_findings(root: Path = ROOT) -> list[str]:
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
        if not path.is_file() or any(part in excluded_parts for part in path.parts):
            continue
        if path.name.endswith(".example") or path.name == ".env.example":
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
    return findings


def _old_uios_dependency_findings(root: Path = ROOT) -> list[str]:
    findings: list[str] = []
    for base in (root / "apps", root / "packages"):
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if any(part in {".venv", "node_modules", ".next", "__pycache__", ".pytest_cache"} for part in path.parts):
                continue
            try:
                if path.stat().st_size > 2_000_000:
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if "/Users/hanschristavian/unified-income-os" in text or "unified-income-os" in text:
                findings.append(str(path.relative_to(root)))
    return findings


def _route_paths() -> tuple[list[str], str | None]:
    code = """
import json
from app.main import app
print(json.dumps(sorted({route.path for route in app.routes})))
"""
    result = _run_python(code)
    if result.returncode != 0:
        return [], (result.stderr or result.stdout).strip()
    try:
        return json.loads(result.stdout), None
    except json.JSONDecodeError as exc:
        return [], f"ROUTE_JSON_DECODE_FAILED: {exc}"


def _staging_db_status(database_url: str | None) -> tuple[str, str]:
    if not database_url:
        return "WARN", "STAGING_DATABASE_URL not provided; DB/migration/backup evidence remains external"
    code = """
from sqlalchemy import create_engine, text
import os
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
with engine.connect() as conn:
    conn.execute(text("select 1"))
print("STAGING_DB_VERIFIED")
"""
    result = _run_python(code, {"DATABASE_URL": database_url})
    if result.returncode == 0:
        return "PASS", "STAGING_DB_VERIFIED"
    note = (result.stdout or result.stderr).strip().splitlines()
    return "FAIL", note[-1] if note else "STAGING_DB_UNAVAILABLE"


def _staging_migration_status(database_url: str | None) -> tuple[str, str]:
    if not database_url:
        return "WARN", "STAGING_DATABASE_URL not provided; migration status remains external"
    alembic_bin = ROOT / ".venv" / "bin" / "alembic"
    if not alembic_bin.exists():
        return "FAIL", "ALEMBIC_BIN_MISSING"
    env = _venv_env({"DATABASE_URL": database_url})
    result = subprocess.run(
        [str(alembic_bin), "-c", "alembic.ini", "current"],
        cwd=ROOT / "apps" / "api",
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    output = (result.stdout or result.stderr).strip().replace("\n", " ")
    if result.returncode != 0:
        return "FAIL", output or "ALEMBIC_CURRENT_FAILED"
    if "(head)" not in output:
        return "FAIL", output or "STAGING_MIGRATION_NOT_AT_HEAD"
    return "PASS", output or "STAGING_MIGRATION_AT_HEAD"


def collect(args: argparse.Namespace) -> dict[str, Any]:
    statuses: dict[str, dict[str, str]] = {}
    warnings: list[str] = []
    blockers: list[str] = []

    docs_missing = [path for path in sorted(REQUIRED_DOCS) if not (ROOT / path).is_file()]
    _status(statuses, "required_docs", "PASS" if not docs_missing else "FAIL", "all required docs present" if not docs_missing else f"missing docs: {docs_missing}")
    blockers.extend(f"missing required doc: {path}" for path in docs_missing)

    env_example = ROOT / "infra" / "deploy" / "staging.env.example"
    if env_example.is_file():
        text = env_example.read_text(encoding="utf-8")
        missing_keys = sorted(key for key in REQUIRED_STAGING_ENV_KEYS if f"{key}=" not in text)
        _status(statuses, "staging_env_example", "PASS" if not missing_keys else "FAIL", "staging env example includes required keys" if not missing_keys else f"missing keys: {missing_keys}")
        blockers.extend(f"staging env example missing key: {key}" for key in missing_keys)
    else:
        _status(statuses, "staging_env_example", "FAIL", "infra/deploy/staging.env.example missing")
        blockers.append("infra/deploy/staging.env.example missing")

    if VENV_PYTHON.exists():
        _status(statuses, "venv_python", "PASS", str(VENV_PYTHON))
    else:
        _status(statuses, "venv_python", "FAIL", "VENV_PYTHON_MISSING")
        blockers.append("VENV_PYTHON_MISSING")

    route_paths, route_error = _route_paths() if VENV_PYTHON.exists() else ([], "VENV_PYTHON_MISSING")
    if route_error:
        _status(statuses, "route_registry", "FAIL", route_error)
        blockers.append("FastAPI route registry unavailable")
    else:
        forbidden = sorted(path for path in route_paths if any(token in path.lower() for token in FORBIDDEN_ROUTE_TOKENS))
        _status(statuses, "forbidden_routes", "PASS" if not forbidden else "FAIL", "no outbound-looking route paths" if not forbidden else f"forbidden paths: {forbidden}")
        blockers.extend(f"forbidden route path: {path}" for path in forbidden)

    secret_findings = _secret_findings()
    _status(statuses, "secret_scan", "PASS" if not secret_findings else "FAIL", "no obvious real secrets" if not secret_findings else f"secret findings: {secret_findings[:5]}")
    blockers.extend(secret_findings)

    old_uios_findings = _old_uios_dependency_findings()
    _status(statuses, "old_uios_dependency_scan", "PASS" if not old_uios_findings else "FAIL", "no old UIOS runtime dependency in apps/packages" if not old_uios_findings else f"old UIOS references: {old_uios_findings[:5]}")
    blockers.extend(f"old UIOS runtime dependency: {finding}" for finding in old_uios_findings)

    target_name = args.target_name or os.environ.get("STAGING_TARGET_NAME", "").strip()
    api_url = (args.api_url or os.environ.get("STAGING_API_URL", "")).rstrip("/")
    web_url = (args.web_url or os.environ.get("STAGING_WEB_URL", "")).rstrip("/")
    database_url = args.database_url or os.environ.get("STAGING_DATABASE_URL", "")

    if target_name:
        _status(statuses, "staging_target", "PASS", target_name)
    else:
        _status(statuses, "staging_target", "WARN", "STAGING_TARGET_NAME not provided")
        warnings.append("staging target not provided")
        if args.require_target:
            blockers.append("staging target required but missing")

    if api_url:
        ok, note = _http_get(f"{api_url}/health")
        _status(statuses, "staging_api_health", "PASS" if ok else "FAIL", note)
        if not ok:
            blockers.append(f"staging API health failed: {note}")
        ok, note = _http_get(f"{api_url}/version")
        _status(statuses, "staging_api_version", "PASS" if ok else "FAIL", note)
        if not ok:
            blockers.append(f"staging API version failed: {note}")
    else:
        _status(statuses, "staging_api_health", "WARN", "STAGING_API_URL not provided")
        _status(statuses, "staging_api_version", "WARN", "STAGING_API_URL not provided")
        warnings.append("staging API URL not provided")
        if args.require_target:
            blockers.append("staging API URL required but missing")

    if web_url:
        ok, note = _http_get(web_url)
        _status(statuses, "staging_web", "PASS" if ok else "FAIL", note)
        if not ok:
            blockers.append(f"staging web check failed: {note}")
    else:
        _status(statuses, "staging_web", "WARN", "STAGING_WEB_URL not provided")
        warnings.append("staging web URL not provided")
        if args.require_target:
            blockers.append("staging web URL required but missing")

    db_status, db_note = _staging_db_status(database_url)
    _status(statuses, "staging_database", db_status, db_note)
    if db_status == "FAIL":
        blockers.append(f"staging DB check failed: {db_note}")
    elif db_status == "WARN":
        warnings.append(db_note)

    migration_status, migration_note = _staging_migration_status(database_url)
    _status(statuses, "staging_migration_current", migration_status, migration_note)
    if migration_status == "FAIL":
        blockers.append(f"staging migration check failed: {migration_note}")
    elif migration_status == "WARN":
        warnings.append(migration_note)

    backup_artifact = args.backup_artifact or os.environ.get("STAGING_BACKUP_ARTIFACT", "")
    if backup_artifact:
        backup_path = Path(backup_artifact)
        _status(statuses, "staging_backup_artifact", "PASS" if backup_path.is_file() else "FAIL", str(backup_path))
        if not backup_path.is_file():
            blockers.append("staging backup artifact path does not exist")
    else:
        _status(statuses, "staging_backup_artifact", "WARN", "STAGING_BACKUP_ARTIFACT not provided")
        warnings.append("staging backup/restore artifact not provided")

    monitoring_evidence = args.monitoring_evidence or os.environ.get("STAGING_MONITORING_ALERT_EVIDENCE", "")
    if monitoring_evidence:
        evidence_path = Path(monitoring_evidence)
        _status(statuses, "staging_monitoring_alert", "PASS" if evidence_path.is_file() else "FAIL", str(evidence_path))
        if not evidence_path.is_file():
            blockers.append("staging monitoring alert evidence path does not exist")
    else:
        _status(statuses, "staging_monitoring_alert", "WARN", "STAGING_MONITORING_ALERT_EVIDENCE not provided")
        warnings.append("staging monitoring alert evidence not provided")

    if blockers:
        verdict = "STAGING_DRILL_FAIL"
    elif any(item["status"] == "WARN" for item in statuses.values()):
        verdict = "STAGING_DRILL_BLOCKED_EXTERNAL_TARGET"
    else:
        verdict = "STAGING_DRILL_PASS"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "verdict": verdict,
        "readiness_cap": "FRIENDLY_PILOT_READY",
        "paid_branch_pilot_ready": False,
        "target": {
            "name": target_name or None,
            "api_url": api_url or None,
            "web_url": web_url or None,
            "database_url_provided": bool(database_url),
        },
        "summary": {
            "pass_count": sum(1 for item in statuses.values() if item["status"] == "PASS"),
            "warn_count": sum(1 for item in statuses.values() if item["status"] == "WARN"),
            "fail_count": sum(1 for item in statuses.values() if item["status"] == "FAIL"),
        },
        "statuses": statuses,
        "warnings": warnings,
        "blockers": blockers,
        "next_required_evidence": [
            "Choose named staging target and owner",
            "Configure staging secrets outside repo",
            "Run Alembic migrations against staging DB",
            "Run seed only into explicitly marked staging demo tenant",
            "Run staging backup/restore and save evidence",
            "Run API/web smoke checks against staging URLs",
            "Trigger and capture monitoring alert evidence",
        ],
    }


def write_reports(payload: dict[str, Any], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    latest_md = output.with_suffix(".md")
    lines = [
        "# Staging Deployment Drill Latest",
        "",
        f"- generated_at: `{payload['generated_at']}`",
        f"- verdict: `{payload['verdict']}`",
        f"- readiness_cap: `{payload['readiness_cap']}`",
        f"- paid_branch_pilot_ready: `{payload['paid_branch_pilot_ready']}`",
        "",
        "## Status",
        "",
        "| Check | Status | Note |",
        "|---|---|---|",
    ]
    for key, item in payload["statuses"].items():
        lines.append(f"| `{key}` | `{item['status']}` | {item['note']} |")
    lines.extend(["", "## Blockers", ""])
    lines.extend(f"- {blocker}" for blocker in payload["blockers"]) if payload["blockers"] else lines.append("- None.")
    lines.extend(["", "## Warnings", ""])
    lines.extend(f"- {warning}" for warning in payload["warnings"]) if payload["warnings"] else lines.append("- None.")
    lines.extend(["", "## Next Required Evidence", ""])
    lines.extend(f"- {item}" for item in payload["next_required_evidence"])
    latest_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="UIOS SaaS staging deployment drill verifier")
    parser.add_argument("--target-name")
    parser.add_argument("--api-url")
    parser.add_argument("--web-url")
    parser.add_argument("--database-url")
    parser.add_argument("--backup-artifact")
    parser.add_argument("--monitoring-evidence")
    parser.add_argument("--require-target", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()

    payload = collect(args)
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    write_reports(payload, output)

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"Staging deployment drill verdict: {payload['verdict']}")
        print(f"Summary: PASS={payload['summary']['pass_count']} WARN={payload['summary']['warn_count']} FAIL={payload['summary']['fail_count']}")
        print(f"Report: {output.relative_to(ROOT)}")
        print(f"Report: {output.with_suffix('.md').relative_to(ROOT)}")

    if payload["verdict"] == "STAGING_DRILL_FAIL":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
