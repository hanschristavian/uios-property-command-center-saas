#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "results" / "localization"

PILOT_DOCS = [
    ROOT / "docs" / "pilot_packet" / "01_ONE_PAGE_PITCH.md",
    ROOT / "docs" / "pilot_packet" / "02_DEMO_WALKTHROUGH.md",
    ROOT / "docs" / "pilot_packet" / "03_FRIENDLY_PILOT_SCOPE.md",
    ROOT / "docs" / "pilot_packet" / "04_DATA_REQUEST_TEMPLATE.md",
    ROOT / "docs" / "pilot_packet" / "05_SAFETY_AND_COMPLIANCE_SUMMARY.md",
    ROOT / "docs" / "pilot_packet" / "06_PRICING_OPTIONS_FOR_FIRST_PILOT.md",
    ROOT / "docs" / "pilot_packet" / "07_DEMO_FEEDBACK_FORM.md",
    ROOT / "docs" / "FRIENDLY_PILOT_NEXT_STEPS.md",
]

WEB_COPY_FILES = [
    ROOT / "apps" / "web" / "components" / "AppShell.tsx",
    ROOT / "apps" / "web" / "components" / "AgentActionQueue.tsx",
    ROOT / "apps" / "web" / "components" / "ApprovalDecisionPanel.tsx",
    ROOT / "apps" / "web" / "components" / "ImportWorkflowPanel.tsx",
    ROOT / "apps" / "web" / "components" / "InviteUserForm.tsx",
    ROOT / "apps" / "web" / "components" / "LoginForm.tsx",
    ROOT / "apps" / "web" / "components" / "LogoutPanel.tsx",
    ROOT / "apps" / "web" / "components" / "MfaSetupPanel.tsx",
    ROOT / "apps" / "web" / "components" / "PasswordRecoveryPanel.tsx",
    ROOT / "apps" / "web" / "components" / "RunMatchButton.tsx",
    ROOT / "apps" / "web" / "components" / "SourceEvidencePanel.tsx",
    ROOT / "apps" / "web" / "components" / "WabaWorkflowPanel.tsx",
    ROOT / "apps" / "web" / "app" / "dashboard" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "imports" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "listings" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "buyer-requests" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "matches" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "deal-radar" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "waba-inbox" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "approvals" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "manager" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "hq" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "branch-admin" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "branch-admin" / "users" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "branch-admin" / "invites" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "branch-admin" / "subscription" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "branch-admin" / "waba" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "branch-admin" / "routing" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "branch-admin" / "sessions" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "branch-admin" / "auth-email-events" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "super-admin" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "super-admin" / "organizations" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "super-admin" / "subscriptions" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "super-admin" / "usage" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "login" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "logout" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "account" / "session" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "account" / "security" / "page.tsx",
    ROOT / "apps" / "web" / "app" / "accept-invite" / "page.tsx",
]

TECHNICAL_TERMS = [
    "UIOS",
    "KAIROS",
    "WABA",
    "API",
    "MVP",
    "CRM",
    "tenant",
    "lead",
    "listing",
    "buyer",
    "renter",
    "draft",
    "approval",
    "source evidence",
    "route path",
    "enum/status",
    "DB/API field",
]

SNIPPET_DENYLIST = {
    "idle",
    "running",
    "done",
    "blocked",
    "listings",
    "buyer-requests",
    "leads",
    "sold-comps",
}


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def markdown_to_simple_html(markdown: str) -> str:
    lines: list[str] = []
    in_code = False
    list_open = False
    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        if line.startswith("```"):
            if list_open:
                lines.append("</ul>")
                list_open = False
            if in_code:
                lines.append("</code></pre>")
                in_code = False
            else:
                lines.append("<pre><code>")
                in_code = True
            continue
        if in_code:
            lines.append(html.escape(line))
            continue
        if not line.strip():
            if list_open:
                lines.append("</ul>")
                list_open = False
            continue
        if line.startswith("# "):
            if list_open:
                lines.append("</ul>")
                list_open = False
            lines.append(f"<h2>{html.escape(line[2:].strip())}</h2>")
        elif line.startswith("## "):
            if list_open:
                lines.append("</ul>")
                list_open = False
            lines.append(f"<h3>{html.escape(line[3:].strip())}</h3>")
        elif line.startswith("### "):
            if list_open:
                lines.append("</ul>")
                list_open = False
            lines.append(f"<h4>{html.escape(line[4:].strip())}</h4>")
        elif line.startswith("- "):
            if not list_open:
                lines.append("<ul>")
                list_open = True
            lines.append(f"<li>{html.escape(line[2:].strip())}</li>")
        elif re.match(r"\d+\.\s+", line):
            if list_open:
                lines.append("</ul>")
                list_open = False
            lines.append(f"<p>{html.escape(line)}</p>")
        else:
            if list_open:
                lines.append("</ul>")
                list_open = False
            lines.append(f"<p>{html.escape(line)}</p>")
    if list_open:
        lines.append("</ul>")
    if in_code:
        lines.append("</code></pre>")
    return "\n".join(lines)


def extract_tsx_copy(source: str) -> list[str]:
    snippets: list[str] = []

    patterns = [
        r"\b(?:title|description|label|detail|reason|placeholder)=\{?\"([^\"]{2,})\"\}?",
        r"\b(?:label|value|title|description|detail|metric|queue|next_step|status)\s*:\s*\"([^\"]{2,})\"",
        r"\b(?:setState|setStatus|setMessage|useState)\(\"([^\"]{2,})\"\)",
        r">\s*([^<>{}\n][^<>{}]{2,120})\s*<",
    ]
    for pattern in patterns:
        for match in re.finditer(pattern, source):
            value = re.sub(r"\s+", " ", match.group(1).strip())
            if not value or value.startswith(("/", ".", "#")):
                continue
            if value in snippets:
                continue
            if _looks_like_code_only(value):
                continue
            snippets.append(value)
    return snippets


def _looks_like_code_only(value: str) -> bool:
    lowered = value.casefold().strip()
    if lowered in SNIPPET_DENYLIST:
        return True
    code_markers = ("const ", "let ", "useState", "setState", "setStatus", "setMessage", "=>", " as ", "Record<", "Promise<")
    if any(marker in value for marker in code_markers):
        return True
    if value.startswith(("(", ")", "{", "}", "[", "]")):
        return True
    if value.endswith(("=>", ");", "};")):
        return True
    if re.fullmatch(r"[A-Za-z]+(?:\.[A-Za-z]+)+", value):
        return True
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        return True
    if re.fullmatch(r"[A-Z0-9_./{}:-]+", value):
        return True
    if value.startswith("http://") or value.startswith("https://"):
        return True
    return False


def build_report() -> dict[str, object]:
    generated_at = datetime.now(timezone.utc).isoformat()
    pilot_docs = [{"path": rel(path), "content": read(path)} for path in PILOT_DOCS if path.exists()]
    web_copy = []
    for path in WEB_COPY_FILES:
        if not path.exists():
            continue
        snippets = extract_tsx_copy(read(path))
        if snippets:
            web_copy.append({"path": rel(path), "snippets": snippets})
    return {
        "generated_at": generated_at,
        "purpose": "Clean Indonesian language review bundle for ChatGPT or human reviewer",
        "review_instruction": "Review only Indonesian language clarity, tone, and naturalness. Do not propose code/API/route changes. Keep technical terms if they are listed as intentional.",
        "technical_terms_to_keep": TECHNICAL_TERMS,
        "pilot_docs": pilot_docs,
        "web_copy": web_copy,
    }


def write_markdown(report: dict[str, object]) -> Path:
    path = OUT_DIR / "indonesian_review_bundle.md"
    lines = [
        "# UIOS Indonesian Language Review Bundle",
        "",
        f"Generated at: `{report['generated_at']}`",
        "",
        "## Reviewer Instruction",
        "",
        str(report["review_instruction"]),
        "",
        "## Technical Terms To Keep",
        "",
        ", ".join(str(item) for item in report["technical_terms_to_keep"]),
        "",
        "## Web UI Copy",
        "",
    ]
    for item in report["web_copy"]:
        lines.extend([f"### `{item['path']}`", ""])
        for snippet in item["snippets"]:
            lines.append(f"- {snippet}")
        lines.append("")
    lines.extend(["## Pilot Packet Docs", ""])
    for item in report["pilot_docs"]:
        lines.extend([f"### `{item['path']}`", "", str(item["content"]).strip(), ""])
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_html(report: dict[str, object]) -> Path:
    path = OUT_DIR / "indonesian_review_bundle.html"
    web_sections = []
    for item in report["web_copy"]:
        snippets = "\n".join(f"<li>{html.escape(snippet)}</li>" for snippet in item["snippets"])
        web_sections.append(
            f"""
            <section class="source">
              <h3>{html.escape(item['path'])}</h3>
              <ul>{snippets}</ul>
            </section>
            """
        )
    doc_sections = []
    for item in report["pilot_docs"]:
        doc_sections.append(
            f"""
            <section class="source">
              <h3>{html.escape(item['path'])}</h3>
              {markdown_to_simple_html(str(item['content']))}
            </section>
            """
        )
    html_doc = f"""<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>UIOS Indonesian Language Review Bundle</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.55;
      margin: 0;
      color: #17201b;
      background: #f7f8f7;
    }}
    main {{
      max-width: 980px;
      margin: 0 auto;
      padding: 32px 20px 72px;
    }}
    header, section.source {{
      background: #fff;
      border: 1px solid #dfe5df;
      border-radius: 8px;
      padding: 20px;
      margin-bottom: 16px;
    }}
    h1 {{ margin: 0 0 8px; font-size: 28px; }}
    h2 {{ margin-top: 0; font-size: 22px; }}
    h3 {{ margin-top: 0; color: #0f766e; }}
    h4 {{ margin-bottom: 4px; }}
    code, pre {{
      background: #eef2ef;
      border-radius: 6px;
      padding: 2px 5px;
    }}
    pre {{
      padding: 12px;
      overflow-x: auto;
    }}
    .meta {{
      color: #58645f;
      font-size: 14px;
    }}
    .instruction {{
      border-left: 4px solid #0f766e;
      padding-left: 12px;
      margin-top: 16px;
      font-weight: 600;
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>UIOS Indonesian Language Review Bundle</h1>
      <div class="meta">Generated at: {html.escape(str(report['generated_at']))}</div>
      <p class="instruction">{html.escape(str(report['review_instruction']))}</p>
      <p><strong>Technical terms to keep:</strong> {html.escape(", ".join(str(item) for item in report['technical_terms_to_keep']))}</p>
    </header>

    <section class="source">
      <h2>Web UI Copy</h2>
      <p>These are extracted user-facing strings from the web app. Some API enum values and product terms are intentionally kept.</p>
    </section>
    {''.join(web_sections)}

    <section class="source">
      <h2>Pilot Packet Docs</h2>
      <p>These are the client-facing pilot documents translated for Indonesian review.</p>
    </section>
    {''.join(doc_sections)}
  </main>
</body>
</html>
"""
    path.write_text(html_doc, encoding="utf-8")
    return path


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = build_report()
    json_path = OUT_DIR / "indonesian_review_bundle.json"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path = write_markdown(report)
    html_path = write_html(report)
    print(f"wrote {html_path.relative_to(ROOT)}")
    print(f"wrote {md_path.relative_to(ROOT)}")
    print(f"wrote {json_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
