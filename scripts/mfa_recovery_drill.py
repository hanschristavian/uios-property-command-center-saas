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


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results" / "auth" / "mfa_recovery_drill"
DEFAULT_OUTPUT = RESULTS_DIR / "latest.json"
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"

REQUIRED_DOCS = {
    "docs/AUTH_MFA_TOTP_FOUNDATION.md",
    "docs/AUTH_MFA_ROLLOUT_POLICY.md",
    "docs/AUTH_MFA_RECOVERY_OPERATIONS_DRILL.md",
    "docs/AUTH_MFA_SSO_WAIVER_TEMPLATE.md",
    "docs/AUTH_RBAC_PRODUCTION_DESIGN.md",
    "docs/AUTH_RBAC_PRODUCTION_GAP.md",
    "docs/MONITORING_AND_LOGGING_PLAN.md",
    "docs/SUPPORT_AND_ESCALATION_PLAN.md",
    "docs/PAID_PILOT_GATE_EVIDENCE.md",
}

REQUIRED_ROUTES = {
    "/auth/mfa/status",
    "/auth/mfa/setup/start",
    "/auth/mfa/setup/confirm",
    "/auth/mfa/verify-login",
    "/auth/mfa/disable",
}

FORBIDDEN_ROUTE_TOKENS = {
    "/send",
    "/waba/send",
    "/waba-manual-send",
    "/messages/send",
    "/meta/send",
    "/auto-reply",
}

REQUIRED_MODEL_MARKERS = {
    "mfa_status",
    "mfa_required",
    "mfa_totp_secret",
    "mfa_enabled_at",
    "mfa_last_verified_at",
    "AuthMfaRecoveryCode",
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


def _secret_findings(root: Path = ROOT) -> list[str]:
    excluded_parts = {".git", ".venv", "node_modules", ".next", "__pycache__", ".pytest_cache", "results"}
    patterns = [
        ("OPENAI_API_KEY", re.compile(r"OPENAI_API_KEY\s*=\s*sk-[A-Za-z0-9_-]{20,}")),
        ("ANTHROPIC_API_KEY", re.compile(r"ANTHROPIC_API_KEY\s*=\s*sk-ant-[A-Za-z0-9_-]{20,}")),
        ("META_ACCESS_TOKEN", re.compile(r"META_ACCESS_TOKEN\s*=\s*(?!changeme|example|placeholder|dummy|test)[A-Za-z0-9._-]{20,}", re.I)),
        ("WABA_ACCESS_TOKEN", re.compile(r"WABA_ACCESS_TOKEN\s*=\s*(?!changeme|example|placeholder|dummy|test)[A-Za-z0-9._-]{20,}", re.I)),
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


def _model_markers_present() -> tuple[set[str], str | None]:
    code = """
from app.db.models import core as models
user_columns = set(models.User.__table__.columns.keys())
markers = set()
for field in ["mfa_status", "mfa_required", "mfa_totp_secret", "mfa_enabled_at", "mfa_last_verified_at"]:
    if field in user_columns:
        markers.add(field)
if hasattr(models, "AuthMfaRecoveryCode"):
    markers.add("AuthMfaRecoveryCode")
print("\\n".join(sorted(markers)))
"""
    result = _run_python(code)
    if result.returncode != 0:
        return set(), (result.stderr or result.stdout).strip()
    return set(result.stdout.splitlines()), None


def _focused_mfa_tests() -> tuple[bool, str]:
    result = subprocess.run(
        [
            str(VENV_PYTHON),
            "-m",
            "pytest",
            "apps/api/app/tests/test_mfa_totp_flow.py",
            "-q",
        ],
        cwd=ROOT,
        env=_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def collect(*, require_policy: bool = False, run_tests: bool = True) -> dict[str, Any]:
    statuses: dict[str, dict[str, str]] = {}
    blockers: list[str] = []
    warnings: list[str] = []

    missing_docs = sorted(path for path in REQUIRED_DOCS if not (ROOT / path).is_file())
    _status(statuses, "required_docs", "PASS" if not missing_docs else "FAIL", "required MFA docs present" if not missing_docs else f"missing docs: {missing_docs}")
    blockers.extend(f"missing required doc: {path}" for path in missing_docs)

    if VENV_PYTHON.exists():
        _status(statuses, "venv_python", "PASS", str(VENV_PYTHON))
    else:
        _status(statuses, "venv_python", "FAIL", "VENV_PYTHON_MISSING")
        blockers.append("VENV_PYTHON_MISSING")

    route_paths, route_error = _route_paths() if VENV_PYTHON.exists() else ([], "VENV_PYTHON_MISSING")
    if route_error:
        _status(statuses, "mfa_routes", "FAIL", route_error)
        blockers.append("FastAPI route registry unavailable")
    else:
        missing_routes = sorted(REQUIRED_ROUTES - set(route_paths))
        _status(statuses, "mfa_routes", "PASS" if not missing_routes else "FAIL", "all MFA routes registered" if not missing_routes else f"missing routes: {missing_routes}")
        blockers.extend(f"missing MFA route: {route}" for route in missing_routes)

        forbidden = sorted(path for path in route_paths if any(token in path.lower() for token in FORBIDDEN_ROUTE_TOKENS))
        _status(statuses, "forbidden_routes", "PASS" if not forbidden else "FAIL", "no outbound-looking route paths" if not forbidden else f"forbidden routes: {forbidden}")
        blockers.extend(f"forbidden route path: {path}" for path in forbidden)

    markers, marker_error = _model_markers_present() if VENV_PYTHON.exists() else (set(), "VENV_PYTHON_MISSING")
    if marker_error:
        _status(statuses, "mfa_model", "FAIL", marker_error)
        blockers.append("MFA model/schema import unavailable")
    else:
        missing_markers = sorted(REQUIRED_MODEL_MARKERS - markers)
        _status(statuses, "mfa_model", "PASS" if not missing_markers else "FAIL", "MFA model markers present" if not missing_markers else f"missing model markers: {missing_markers}")
        blockers.extend(f"missing MFA model marker: {marker}" for marker in missing_markers)

    migration = ROOT / "apps" / "api" / "app" / "db" / "migrations" / "versions" / "202605310004_mfa_totp_foundation.py"
    _status(statuses, "mfa_migration", "PASS" if migration.is_file() else "FAIL", "MFA migration present" if migration.is_file() else "MFA migration missing")
    if not migration.is_file():
        blockers.append("MFA migration missing")

    if run_tests and VENV_PYTHON.exists():
        ok, output = _focused_mfa_tests()
        _status(statuses, "focused_mfa_tests", "PASS" if ok else "FAIL", output.splitlines()[-1] if output else "no output")
        if not ok:
            blockers.append("focused MFA tests failed")
    else:
        _status(statuses, "focused_mfa_tests", "SKIP", "test execution skipped")

    secrets = _secret_findings()
    _status(statuses, "secret_scan", "PASS" if not secrets else "FAIL", "no obvious real secrets" if not secrets else f"secret findings: {secrets[:5]}")
    blockers.extend(secrets)

    old_uios = _old_uios_dependency_findings()
    _status(statuses, "old_uios_dependency_scan", "PASS" if not old_uios else "FAIL", "no old UIOS runtime dependency in apps/packages" if not old_uios else f"old UIOS references: {old_uios[:5]}")
    blockers.extend(f"old UIOS runtime dependency: {finding}" for finding in old_uios)

    rollout_approved = os.getenv("MFA_ROLLOUT_APPROVED") == "1"
    recovery_owner = os.getenv("MFA_RECOVERY_OWNER", "").strip()
    sso_decision = os.getenv("SSO_DECISION", "").strip()
    policy_ready = rollout_approved and bool(recovery_owner) and bool(sso_decision)
    _status(
        statuses,
        "policy_evidence",
        "PASS" if policy_ready else "WARN",
        "MFA rollout/recovery/SSO policy evidence supplied" if policy_ready else "MFA rollout approval, recovery owner, or SSO decision missing",
    )
    if not policy_ready:
        warnings.append("MFA rollout approval, recovery owner, and SSO decision are not all supplied")
        if require_policy:
            blockers.append("MFA rollout policy evidence required but missing")

    if blockers:
        verdict = "MFA_RECOVERY_DRILL_FAIL"
    elif policy_ready:
        verdict = "MFA_RECOVERY_DRILL_POLICY_READY"
    else:
        verdict = "MFA_RECOVERY_DRILL_LOCAL_PASS_POLICY_BLOCKED"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "verdict": verdict,
        "statuses": statuses,
        "blockers": blockers,
        "warnings": warnings,
        "paid_branch_pilot_ready": False,
        "no_send_status": statuses.get("forbidden_routes", {}).get("status") == "PASS",
        "old_uios_dependency_status": statuses.get("old_uios_dependency_scan", {}).get("status") == "PASS",
        "mfa_policy_ready": policy_ready,
        "next_required_evidence": [
            "MFA_ROLLOUT_APPROVED=1",
            "MFA_RECOVERY_OWNER=<named owner>",
            "SSO_DECISION=<waived/deferred/required/provider>",
            "external security review evidence",
        ],
    }


def write_reports(payload: dict[str, Any], output: Path = DEFAULT_OUTPUT) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_text = json.dumps(payload, indent=2) + "\n"
    latest_json = output
    latest_md = output.with_suffix(".md")
    stamped_json = RESULTS_DIR / f"MFA_RECOVERY_DRILL-{timestamp}.json"
    stamped_md = RESULTS_DIR / f"MFA_RECOVERY_DRILL-{timestamp}.md"
    latest_json.write_text(json_text, encoding="utf-8")
    stamped_json.write_text(json_text, encoding="utf-8")

    lines = [
        "# MFA Recovery Drill Report",
        "",
        f"- generated_at: `{payload['generated_at']}`",
        f"- verdict: `{payload['verdict']}`",
        f"- paid_branch_pilot_ready: `{payload['paid_branch_pilot_ready']}`",
        f"- no_send_status: `{payload['no_send_status']}`",
        f"- old_uios_dependency_status: `{payload['old_uios_dependency_status']}`",
        f"- mfa_policy_ready: `{payload['mfa_policy_ready']}`",
        "",
        "## Checks",
        "",
        "| Key | Status | Note |",
        "|---|---|---|",
    ]
    for key, item in payload["statuses"].items():
        lines.append(f"| `{key}` | `{item['status']}` | {item['note']} |")
    lines.extend(["", "## Blockers", ""])
    lines.extend(f"- {item}" for item in payload["blockers"]) if payload["blockers"] else lines.append("- none")
    lines.extend(["", "## Warnings", ""])
    lines.extend(f"- {item}" for item in payload["warnings"]) if payload["warnings"] else lines.append("- none")
    lines.extend(["", "## Next Required Evidence", ""])
    lines.extend(f"- `{item}`" for item in payload["next_required_evidence"])
    md_text = "\n".join(lines) + "\n"
    latest_md.write_text(md_text, encoding="utf-8")
    stamped_md.write_text(md_text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the UIOS SaaS MFA rollout/recovery drill.")
    parser.add_argument("--json", action="store_true", help="Print JSON payload to stdout.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Path for latest JSON report.")
    parser.add_argument("--require-policy", action="store_true", help="Fail unless rollout approval, recovery owner, and SSO decision evidence are supplied.")
    parser.add_argument("--skip-tests", action="store_true", help="Skip focused MFA pytest execution.")
    args = parser.parse_args()

    payload = collect(require_policy=args.require_policy, run_tests=not args.skip_tests)
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    write_reports(payload, output)

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        summary = {status: sum(1 for item in payload["statuses"].values() if item["status"] == status) for status in {"PASS", "WARN", "FAIL", "SKIP"}}
        print(f"MFA recovery drill verdict: {payload['verdict']}")
        print(f"Summary: PASS={summary.get('PASS', 0)} WARN={summary.get('WARN', 0)} FAIL={summary.get('FAIL', 0)} SKIP={summary.get('SKIP', 0)}")
        print(f"Report: {output}")
        print(f"Report: {output.with_suffix('.md')}")

    return 1 if payload["verdict"] == "MFA_RECOVERY_DRILL_FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
