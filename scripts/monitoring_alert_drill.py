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
RESULTS_DIR = ROOT / "results" / "monitoring_alert_drill"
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
    "docs/MONITORING_AND_LOGGING_PLAN.md",
    "docs/SUPPORT_AND_ESCALATION_PLAN.md",
    "docs/PAID_BRANCH_PILOT_GATE.md",
    "docs/12_OPERATIONS_RUNBOOK.md",
}


def _env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{ROOT / 'packages' / 'property_core'}:{ROOT / 'apps' / 'api'}"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run_python(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(VENV_PYTHON), "-c", code],
        cwd=ROOT,
        env=_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def _http_get(url: str, timeout: float = 8.0) -> tuple[bool, str]:
    try:
        request = Request(url, headers={"User-Agent": "uios-saas-monitoring-drill/1.0"})
        with urlopen(request, timeout=timeout) as response:
            body = response.read(4096).decode("utf-8", errors="replace")
            return 200 <= response.status < 400, f"HTTP {response.status}; {body[:180].replace(chr(10), ' ')}"
    except URLError as exc:
        return False, f"HTTP_UNAVAILABLE: {exc.reason}"
    except Exception as exc:  # pragma: no cover - defensive CLI behavior
        return False, f"HTTP_ERROR: {exc.__class__.__name__}"


def _status(statuses: dict[str, dict[str, str]], key: str, status: str, note: str) -> None:
    statuses[key] = {"status": status, "note": note}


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


def _db_check() -> tuple[str, str]:
    code = """
from sqlalchemy import text
from app.db.session import engine
try:
    with engine.connect() as conn:
        conn.execute(text("select 1"))
except Exception as exc:
    print(f"DB_UNAVAILABLE: {exc.__class__.__name__}")
    raise SystemExit(2)
print("DB_VERIFIED")
"""
    result = _run_python(code)
    if result.returncode == 0:
        return "PASS", "DB_VERIFIED"
    note = (result.stdout or result.stderr).strip().splitlines()
    return "WARN", note[-1] if note else "DB_UNAVAILABLE"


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


def _synthetic_alert_payload() -> dict[str, Any]:
    return {
        "alert_name": "UIOS synthetic monitoring drill",
        "severity": "P1_DATA_ACCESS",
        "condition": "Synthetic health failure drill; no production outage asserted",
        "expected_responder_steps": [
            "Check no outbound send route exists",
            "Check API /health and /version",
            "Check DB select 1",
            "Check latest readiness reports",
            "Record incident note and customer update if pilot users are affected",
        ],
        "safety_boundaries": {
            "waba_send_enabled": False,
            "meta_api_enabled": False,
            "live_llm_enabled": False,
            "whatsapp_scraping_enabled": False,
        },
    }


def collect(args: argparse.Namespace) -> dict[str, Any]:
    statuses: dict[str, dict[str, str]] = {}
    blockers: list[str] = []
    warnings: list[str] = []

    missing_docs = sorted(path for path in REQUIRED_DOCS if not (ROOT / path).is_file())
    _status(statuses, "required_docs", "PASS" if not missing_docs else "FAIL", "all monitoring/support docs present" if not missing_docs else f"missing docs: {missing_docs}")
    blockers.extend(f"missing required doc: {path}" for path in missing_docs)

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
        _status(statuses, "forbidden_routes", "PASS" if not forbidden else "FAIL", "no outbound-looking route paths" if not forbidden else f"forbidden routes: {forbidden}")
        blockers.extend(f"forbidden route path: {path}" for path in forbidden)

    db_status, db_note = _db_check() if VENV_PYTHON.exists() else ("WARN", "VENV_PYTHON_MISSING")
    _status(statuses, "local_db_health", db_status, db_note)
    if db_status == "WARN":
        warnings.append(db_note)

    secret_findings = _secret_findings()
    _status(statuses, "secret_scan", "PASS" if not secret_findings else "FAIL", "no obvious real secrets" if not secret_findings else f"secret findings: {secret_findings[:5]}")
    blockers.extend(secret_findings)

    old_uios = _old_uios_dependency_findings()
    _status(statuses, "old_uios_dependency_scan", "PASS" if not old_uios else "FAIL", "no old UIOS runtime dependency in apps/packages" if not old_uios else f"old UIOS references: {old_uios[:5]}")
    blockers.extend(f"old UIOS runtime dependency: {finding}" for finding in old_uios)

    api_url = (args.api_url or os.environ.get("MONITORING_DRILL_API_URL", "")).rstrip("/")
    web_url = (args.web_url or os.environ.get("MONITORING_DRILL_WEB_URL", "")).rstrip("/")
    alert_evidence = args.alert_evidence or os.environ.get("MONITORING_ALERT_EVIDENCE", "")

    if api_url:
        ok, note = _http_get(f"{api_url}/health")
        _status(statuses, "external_api_health", "PASS" if ok else "FAIL", note)
        if not ok:
            blockers.append(f"external API health failed: {note}")
        ok, note = _http_get(f"{api_url}/version")
        _status(statuses, "external_api_version", "PASS" if ok else "FAIL", note)
        if not ok:
            blockers.append(f"external API version failed: {note}")
    else:
        _status(statuses, "external_api_health", "WARN", "MONITORING_DRILL_API_URL not provided")
        _status(statuses, "external_api_version", "WARN", "MONITORING_DRILL_API_URL not provided")
        warnings.append("external API URL not provided")
        if args.require_external:
            blockers.append("external API URL required but missing")

    if web_url:
        ok, note = _http_get(web_url)
        _status(statuses, "external_web_health", "PASS" if ok else "FAIL", note)
        if not ok:
            blockers.append(f"external web health failed: {note}")
    else:
        _status(statuses, "external_web_health", "WARN", "MONITORING_DRILL_WEB_URL not provided")
        warnings.append("external web URL not provided")
        if args.require_external:
            blockers.append("external web URL required but missing")

    if alert_evidence:
        evidence_path = Path(alert_evidence)
        _status(statuses, "external_alert_evidence", "PASS" if evidence_path.is_file() else "FAIL", str(evidence_path))
        if not evidence_path.is_file():
            blockers.append("external alert evidence path does not exist")
    else:
        _status(statuses, "external_alert_evidence", "WARN", "MONITORING_ALERT_EVIDENCE not provided")
        warnings.append("external monitoring alert evidence not provided")
        if args.require_external:
            blockers.append("external monitoring alert evidence required but missing")

    synthetic_payload = _synthetic_alert_payload()
    _status(statuses, "synthetic_alert_payload", "PASS", "synthetic alert payload generated locally")

    if blockers:
        verdict = "MONITORING_ALERT_DRILL_FAIL"
    elif any(item["status"] == "WARN" for item in statuses.values()):
        verdict = "MONITORING_ALERT_DRILL_LOCAL_PASS_EXTERNAL_ALERT_BLOCKED"
    else:
        verdict = "MONITORING_ALERT_DRILL_PASS"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "verdict": verdict,
        "readiness_cap": "FRIENDLY_PILOT_READY",
        "paid_branch_pilot_ready": False,
        "summary": {
            "pass_count": sum(1 for item in statuses.values() if item["status"] == "PASS"),
            "warn_count": sum(1 for item in statuses.values() if item["status"] == "WARN"),
            "fail_count": sum(1 for item in statuses.values() if item["status"] == "FAIL"),
        },
        "statuses": statuses,
        "warnings": warnings,
        "blockers": blockers,
        "synthetic_alert": synthetic_payload,
        "next_required_evidence": [
            "Choose monitoring provider or platform-native alerting",
            "Configure external API and web uptime checks",
            "Trigger and capture real alert evidence",
            "Assign primary and backup alert responders",
            "Document alert channel and log access",
        ],
    }


def write_reports(payload: dict[str, Any], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    md_path = output.with_suffix(".md")
    lines = [
        "# Monitoring Alert Drill Latest",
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
    lines.extend(["", "## Synthetic Alert", "", f"- alert_name: `{payload['synthetic_alert']['alert_name']}`", f"- severity: `{payload['synthetic_alert']['severity']}`"])
    lines.extend(["", "## Blockers", ""])
    lines.extend(f"- {item}" for item in payload["blockers"]) if payload["blockers"] else lines.append("- None.")
    lines.extend(["", "## Warnings", ""])
    lines.extend(f"- {item}" for item in payload["warnings"]) if payload["warnings"] else lines.append("- None.")
    lines.extend(["", "## Next Required Evidence", ""])
    lines.extend(f"- {item}" for item in payload["next_required_evidence"])
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="UIOS SaaS monitoring alert drill")
    parser.add_argument("--api-url")
    parser.add_argument("--web-url")
    parser.add_argument("--alert-evidence")
    parser.add_argument("--require-external", action="store_true")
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
        print(f"Monitoring alert drill verdict: {payload['verdict']}")
        print(f"Summary: PASS={payload['summary']['pass_count']} WARN={payload['summary']['warn_count']} FAIL={payload['summary']['fail_count']}")
        print(f"Report: {output.relative_to(ROOT)}")
        print(f"Report: {output.with_suffix('.md').relative_to(ROOT)}")

    if payload["verdict"] == "MONITORING_ALERT_DRILL_FAIL":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
