# Codex Prompt — Implement Documentation First

Use this prompt inside `/Users/hanschristavian/unified-income-os`.

```text
You are Codex inside /Users/hanschristavian/unified-income-os.

Goal:
Add a Codex-ready productization documentation package for UIOS Property Command Center — Agency / Developer SaaS Edition.

Before doing anything:
1. Read /Users/hanschristavian/unified-income-os/UIOS_MEMORY.md completely enough to understand current live state and guardrails.
2. Inspect current docs/productization folders if present.
3. Do not modify runtime code.
4. Do not mutate data files.
5. Do not change WABA, Telegram, approval queue, dashboard, listing search, matching, parser, or CRM runtime behavior.

Create folder:
docs/productization/property_command_center/

Create or copy these markdown files:
- INDEX.md
- 00_CODEX_README_START_HERE.md
- 01_MASTERPLAN_UIOS_PROPERTY_SAAS.md
- 02_PRD_UIOS_PROPERTY_COMMAND_CENTER.md
- 03_ARCHITECTURE_ENTERPRISE_SAAS.md
- 04_INFRASTRUCTURE_AND_DEPLOYMENT.md
- 05_DATA_MODEL_AND_DATABASE.md
- 06_API_INTEGRATIONS_AND_WABA.md
- 07_COMPETITOR_ANALYSIS_CLOSIO_RESPOND_SLEEKFLOW_CEKAT.md
- 08_SECURITY_PRIVACY_COMPLIANCE.md
- 09_PRICING_AND_GTM_FOR_AGENCIES.md
- 10_IMPLEMENTATION_ROADMAP_AND_CODEX_SLICES.md
- 11_TESTING_QA_ACCEPTANCE_CRITERIA.md
- 12_OPERATIONS_RUNBOOK_AND_SUPPORT.md
- 13_UI_UX_SPEC_AGENT_MANAGER_HQ.md
- 14_AI_COPILOT_AND_GUARDRAILS.md

Acceptance:
- all files exist;
- docs say Codex must read UIOS_MEMORY.md first;
- docs preserve no autonomous client outbound;
- docs position UIOS Property Command Center against Closio/respond.io/SleekFlow/Cekat;
- docs include branch pilot pricing and enterprise pricing;
- no runtime files changed;
- no production data files changed;
- run safe verification:
  - git diff -- docs/productization/property_command_center/ only
  - python3 scripts/boot_check.py
  - python3 scripts/runtime_health_check.py --strict
  - python3 scripts/telegram_readiness_check.py

Report:
- files created;
- checks run;
- any failures;
- confirm no outbound behavior changed.
```
