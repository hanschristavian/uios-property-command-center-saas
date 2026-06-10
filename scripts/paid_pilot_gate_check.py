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
RESULTS_DIR = ROOT / "results" / "paid_pilot_gate"
DEFAULT_OUTPUT = RESULTS_DIR / "latest.json"
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"

REQUIRED_DOCS = {
    "docs/PAID_BRANCH_PILOT_GATE.md",
    "docs/PAID_PILOT_GATE_EVIDENCE.md",
    "docs/PAID_PILOT_DPA_DATA_POLICY_TEMPLATE.md",
    "docs/BILLING_PAYMENT_OPERATIONS_PLAN.md",
    "docs/AUTH_MFA_SSO_WAIVER_TEMPLATE.md",
    "docs/AUTH_MFA_TOTP_FOUNDATION.md",
    "docs/AUTH_MFA_ROLLOUT_POLICY.md",
    "docs/AUTH_MFA_RECOVERY_OPERATIONS_DRILL.md",
    "docs/AUTH_EMAIL_DELIVERY_FOUNDATION.md",
    "docs/EXTERNAL_SECURITY_REVIEW_CHECKLIST.md",
    "docs/PAID_PILOT_SUPPORT_ASSIGNMENT_TEMPLATE.md",
    "docs/STAGING_DEPLOYMENT_DRILL_REPORT.md",
    "docs/SUPPORT_AND_ESCALATION_PLAN.md",
    "docs/MONITORING_AND_LOGGING_PLAN.md",
}

EVIDENCE_LABELS = {
    "Staging target chosen",
    "Staging deployment run",
    "Staging migration run",
    "Staging backup/restore",
    "Monitoring alert drill",
    "Primary support owner",
    "Backup support owner",
    "Client onboarding sign-off",
    "DPA/data policy approval",
    "Billing/payment operating plan",
    "MFA/SSO waiver or implementation",
    "Auth email delivery",
    "External security review",
}

FORBIDDEN_ROUTE_TOKENS = {
    "/send",
    "/waba/send",
    "/waba-manual-send",
    "/messages/send",
    "/meta/send",
    "/auto-reply",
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


def _parse_evidence_tracker() -> dict[str, str]:
    path = ROOT / "docs" / "PAID_PILOT_GATE_EVIDENCE.md"
    if not path.is_file():
        return {}
    statuses: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or line.startswith("|---") or "Evidence" in line:
            continue
        parts = [part.strip() for part in line.strip("|").split("|")]
        if len(parts) < 2:
            continue
        label, status = parts[0], parts[1]
        if label in EVIDENCE_LABELS:
            statuses[label] = status
    return statuses


def collect(*, require_ready: bool = False) -> dict[str, Any]:
    statuses: dict[str, dict[str, str]] = {}
    blockers: list[str] = []
    warnings: list[str] = []

    missing_docs = sorted(path for path in REQUIRED_DOCS if not (ROOT / path).is_file())
    _status(statuses, "required_docs", "PASS" if not missing_docs else "FAIL", "all paid-pilot gate docs present" if not missing_docs else f"missing docs: {missing_docs}")
    blockers.extend(f"missing required doc: {path}" for path in missing_docs)

    if VENV_PYTHON.exists():
        _status(statuses, "venv_python", "PASS", str(VENV_PYTHON))
    else:
        _status(statuses, "venv_python", "FAIL", "VENV_PYTHON_MISSING")
        blockers.append("VENV_PYTHON_MISSING")

    route_paths, route_error = _route_paths() if VENV_PYTHON.exists() else ([], "VENV_PYTHON_MISSING")
    if route_error:
        _status(statuses, "forbidden_routes", "FAIL", route_error)
        blockers.append("FastAPI route registry unavailable")
    else:
        forbidden = sorted(path for path in route_paths if any(token in path.lower() for token in FORBIDDEN_ROUTE_TOKENS))
        _status(statuses, "forbidden_routes", "PASS" if not forbidden else "FAIL", "no outbound-looking route paths" if not forbidden else f"forbidden routes: {forbidden}")
        blockers.extend(f"forbidden route path: {path}" for path in forbidden)

    secrets = _secret_findings()
    _status(statuses, "secret_scan", "PASS" if not secrets else "FAIL", "no obvious real secrets" if not secrets else f"secret findings: {secrets[:5]}")
    blockers.extend(secrets)

    old_uios = _old_uios_dependency_findings()
    _status(statuses, "old_uios_dependency_scan", "PASS" if not old_uios else "FAIL", "no old UIOS runtime dependency in apps/packages" if not old_uios else f"old UIOS references: {old_uios[:5]}")
    blockers.extend(f"old UIOS runtime dependency: {finding}" for finding in old_uios)

    evidence = _parse_evidence_tracker()
    missing_evidence_rows = sorted(EVIDENCE_LABELS - set(evidence))
    _status(statuses, "evidence_tracker_rows", "PASS" if not missing_evidence_rows else "FAIL", "all required evidence rows present" if not missing_evidence_rows else f"missing rows: {missing_evidence_rows}")
    blockers.extend(f"missing evidence tracker row: {label}" for label in missing_evidence_rows)

    unresolved = {
        label: status
        for label, status in evidence.items()
        if status.upper() not in {"DONE", "APPROVED", "SIGNED", "WAIVED", "VERIFIED"}
    }
    if unresolved:
        _status(statuses, "paid_pilot_evidence", "WARN", f"unresolved evidence: {unresolved}")
        warnings.extend(f"{label}: {status}" for label, status in sorted(unresolved.items()))
        if require_ready:
            blockers.extend(f"paid-pilot evidence unresolved: {label}={status}" for label, status in sorted(unresolved.items()))
    else:
        _status(statuses, "paid_pilot_evidence", "PASS", "all paid-pilot evidence resolved")

    if blockers:
        verdict = "PAID_PILOT_GATE_FAIL"
    elif unresolved:
        verdict = "PAID_PILOT_GATE_BLOCKED"
    else:
        verdict = "PAID_PILOT_GATE_READY_FOR_REVIEW"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "verdict": verdict,
        "supported_readiness_verdict": "FRIENDLY_PILOT_READY",
        "paid_branch_pilot_ready": verdict == "PAID_PILOT_GATE_READY_FOR_REVIEW",
        "summary": {
            "pass_count": sum(1 for item in statuses.values() if item["status"] == "PASS"),
            "warn_count": sum(1 for item in statuses.values() if item["status"] == "WARN"),
            "fail_count": sum(1 for item in statuses.values() if item["status"] == "FAIL"),
        },
        "statuses": statuses,
        "evidence": evidence,
        "warnings": warnings,
        "blockers": blockers,
        "next_required_evidence": [
            "Attach real staging drill evidence",
            "Assign primary and backup support owners",
            "Complete client onboarding sign-off",
            "Approve DPA/data policy",
            "Approve billing/payment operating plan",
            "Implement or waive MFA/SSO in writing",
            "Complete external security review or written waiver",
        ],
    }


def write_reports(payload: dict[str, Any], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    md_path = output.with_suffix(".md")
    lines = [
        "# Paid Pilot Gate Latest",
        "",
        f"- generated_at: `{payload['generated_at']}`",
        f"- verdict: `{payload['verdict']}`",
        f"- supported_readiness_verdict: `{payload['supported_readiness_verdict']}`",
        f"- paid_branch_pilot_ready: `{payload['paid_branch_pilot_ready']}`",
        "",
        "## Status",
        "",
        "| Check | Status | Note |",
        "|---|---|---|",
    ]
    for key, item in payload["statuses"].items():
        lines.append(f"| `{key}` | `{item['status']}` | {item['note']} |")
    lines.extend(["", "## Evidence", "", "| Evidence | Status |", "|---|---|"])
    for key, value in payload["evidence"].items():
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Blockers", ""])
    lines.extend(f"- {item}" for item in payload["blockers"]) if payload["blockers"] else lines.append("- None.")
    lines.extend(["", "## Warnings", ""])
    lines.extend(f"- {item}" for item in payload["warnings"]) if payload["warnings"] else lines.append("- None.")
    lines.extend(["", "## Next Required Evidence", ""])
    lines.extend(f"- {item}" for item in payload["next_required_evidence"])
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="UIOS SaaS paid pilot gate checker")
    parser.add_argument("--require-ready", action="store_true", help="Exit nonzero unless all paid-pilot evidence is resolved")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()

    payload = collect(require_ready=args.require_ready)
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    write_reports(payload, output)

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"Paid pilot gate verdict: {payload['verdict']}")
        print(f"Summary: PASS={payload['summary']['pass_count']} WARN={payload['summary']['warn_count']} FAIL={payload['summary']['fail_count']}")
        print(f"Report: {output.relative_to(ROOT)}")
        print(f"Report: {output.with_suffix('.md').relative_to(ROOT)}")

    if payload["verdict"] == "PAID_PILOT_GATE_FAIL":
        return 1
    if args.require_ready and payload["verdict"] != "PAID_PILOT_GATE_READY_FOR_REVIEW":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
