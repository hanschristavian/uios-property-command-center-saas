#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT_DIR = ROOT / "results" / "localization"

WEB_SURFACES = [
    ROOT / "apps" / "web" / "app",
    ROOT / "apps" / "web" / "components",
]

DOC_SURFACES = [
    ROOT / "docs" / "pilot_packet" / "01_ONE_PAGE_PITCH.md",
    ROOT / "docs" / "pilot_packet" / "02_DEMO_WALKTHROUGH.md",
    ROOT / "docs" / "pilot_packet" / "03_FRIENDLY_PILOT_SCOPE.md",
    ROOT / "docs" / "pilot_packet" / "04_DATA_REQUEST_TEMPLATE.md",
    ROOT / "docs" / "pilot_packet" / "05_SAFETY_AND_COMPLIANCE_SUMMARY.md",
    ROOT / "docs" / "pilot_packet" / "06_PRICING_OPTIONS_FOR_FIRST_PILOT.md",
    ROOT / "docs" / "pilot_packet" / "07_DEMO_FEEDBACK_FORM.md",
    ROOT / "docs" / "FRIENDLY_PILOT_NEXT_STEPS.md",
]

FAIL_PHRASES = [
    "One-Page Friendly Pilot Pitch",
    "Friendly Pilot Demo Walkthrough",
    "Friendly Pilot Scope",
    "Data Request Template",
    "Safety And Compliance Summary",
    "Pricing Options For First Pilot",
    "Demo Feedback Form",
    "Friendly Pilot Next Steps",
    "Who It Is For",
    "What Not To Promise",
    "No Hidden Auto-Send",
    "No records returned by API",
    "Outbound is blocked",
    "Branch Manager",
    "WABA Inbox",
    "Current Session",
    "Account Security",
    "Security Controls",
    "Top Match Explanation",
    "No matches returned",
    "Conversation Detail",
    "Active session control foundation",
    "Manual-copy pilot invite flow",
    "Live email is disabled",
    "Agents answer inside the webapp",
    "Hari Ini Agen",
    "Stage lead",
    "Scope cabang",
    "Warning import",
    "Mode outbound",
    "Backfill terawasi",
    "Task survei saja",
    "Menunggu approval",
    "Approval tidak mengirim",
    "data dijaga per tenant",
    "Mode kirim nonaktif",
    "Kirim Nonaktif",
    "Permintaan Buyer",
    "Event Email",
    "Session Akun",
    "service tindakan",
    "Diblokir/offline",
    "Tunda 7 Hari",
    "Tunda 30 Hari",
    "Follow-up 90 Hari",
    "Draft/review saja",
    "Temperatur Lead",
    "Status Diblokir",
    "Lead tanpa owner",
    "Lead stale",
    "Set action berikutnya",
    "Review antrian",
    "Draft/review",
    "Inbound WABA Terbaru",
]

TECHNICAL_TERMS = [
    "UIOS",
    "KAIROS",
    "WABA",
    "API",
    "MVP",
    "CRM",
    "CSV",
    "JSON",
    "HTTP",
    "URL",
    "ID",
    "CSRF",
    "MFA",
    "TOTP",
    "OTP",
    "SSO",
    "LLM",
    "Meta",
    "WhatsApp",
    "tenant",
    "branch",
    "lead",
    "listing",
    "buyer",
    "renter",
    "draft",
    "approval",
    "pipeline",
    "dashboard",
    "workflow",
    "import",
    "source",
    "score",
    "confidence",
    "freshness",
    "follow-up",
    "owner",
    "role",
    "seat",
    "subscription",
    "support",
    "staging",
    "production",
    "local",
    "friendly-pilot",
    "paid",
    "pilot",
    "demo",
    "route",
    "endpoint",
    "dev",
    "cookie",
    "session",
    "token",
    "password",
    "email",
    "login",
    "logout",
    "recovery",
    "invite",
    "reset",
    "raw",
    "hash",
    "live",
    "auto-send",
]


def iter_files() -> list[Path]:
    files: list[Path] = []
    for surface in WEB_SURFACES:
        files.extend(path for path in surface.rglob("*.tsx") if path.is_file())
    files.extend(path for path in DOC_SURFACES if path.exists())
    return sorted(files)


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def allowed_failure_context(text: str, phrase: str, offset: int) -> bool:
    if phrase == "Kirim Nonaktif":
        prefix = text[max(0, offset - len("Mode ")) : offset]
        return prefix == "Mode "
    return False


def scan() -> dict[str, object]:
    failures: list[dict[str, object]] = []
    warnings: list[dict[str, object]] = []
    files = iter_files()

    missing_docs = [str(path.relative_to(ROOT)) for path in DOC_SURFACES if not path.exists()]
    for item in missing_docs:
        failures.append({"file": item, "line": 0, "issue": "required_localized_doc_missing"})

    for path in files:
        text = path.read_text(encoding="utf-8")
        rel = str(path.relative_to(ROOT))
        for phrase in FAIL_PHRASES:
            offset = text.find(phrase)
            while offset >= 0:
                if not allowed_failure_context(text, phrase, offset):
                    failures.append({"file": rel, "line": line_number(text, offset), "issue": f"english_phrase:{phrase}"})
                offset = text.find(phrase, offset + len(phrase))
        # Keep warnings conservative. Technical/product terms are expected; fail phrases above
        # catch known English copy regressions without flagging route names or API vocabulary.

    verdict = "LOCALIZATION_FAIL" if failures else ("LOCALIZATION_PASS_WITH_WARNINGS" if warnings else "LOCALIZATION_PASS")
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "verdict": verdict,
        "files_scanned": len(files),
        "fail_count": len(failures),
        "warn_count": len(warnings),
        "failures": failures,
        "warnings": warnings[:100],
        "intentional_terms": TECHNICAL_TERMS,
        "scope": {
            "web": [str(path.relative_to(ROOT)) for path in WEB_SURFACES],
            "docs": [str(path.relative_to(ROOT)) for path in DOC_SURFACES],
        },
    }


def _technical_only(phrase: str) -> bool:
    words = re.findall(r"[A-Za-z][A-Za-z-]*", phrase)
    if not words:
        return True
    allowed = {term.casefold() for term in TECHNICAL_TERMS}
    return all(word.casefold() in allowed for word in words)


def write_reports(report: dict[str, object]) -> None:
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    (RESULT_DIR / "latest.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    failures = report["failures"] if isinstance(report["failures"], list) else []
    warnings = report["warnings"] if isinstance(report["warnings"], list) else []
    lines = [
        "# Localization Check",
        "",
        f"- generated_at: `{report['generated_at']}`",
        f"- verdict: `{report['verdict']}`",
        f"- files_scanned: `{report['files_scanned']}`",
        f"- failures: `{report['fail_count']}`",
        f"- warnings: `{report['warn_count']}`",
        "",
        "## Failures",
    ]
    if failures:
        for item in failures:
            lines.append(f"- `{item['file']}:{item['line']}` {item['issue']}")
    else:
        lines.append("- none")
    lines.extend(["", "## Warnings"])
    if warnings:
        for item in warnings[:50]:
            lines.append(f"- `{item['file']}:{item['line']}` {item['issue']}")
    else:
        lines.append("- none")
    lines.extend(
        [
            "",
            "## Intentional English/Technical Terms",
            "",
            ", ".join(TECHNICAL_TERMS),
            "",
        ]
    )
    (RESULT_DIR / "latest.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    report = scan()
    write_reports(report)
    print(f"LOCALIZATION verdict={report['verdict']} files={report['files_scanned']} fail={report['fail_count']} warn={report['warn_count']}")
    return 1 if report["verdict"] == "LOCALIZATION_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
