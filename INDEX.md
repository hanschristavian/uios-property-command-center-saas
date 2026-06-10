# UIOS Property Command Center — Codex Documentation Bundle

Date: 2026-05-21
Base system: `/Users/hanschristavian/unified-income-os/UIOS_MEMORY.md`
Target product: **UIOS Property Command Center — Agency / Developer SaaS Edition**

## Purpose

This bundle converts the current UIOS CRM PROPERTY system into a Codex-ready productization package for a property-company SaaS offering. It uses UIOS as the base model and upgrades it into an agency/developer-grade system that can compete with property CRMs such as Closio Estate while preserving UIOS's core safety law: draft/rank/review, no hidden client outbound, strong auditability, and property-specific intelligence.

## Codex boot order

Before implementation, Codex must read these files in this order from the repo:

1. `/Users/hanschristavian/unified-income-os/UIOS_MEMORY.md`
2. Current master plan / PRD / architecture files in the repo, if present
3. This bundle's `00_CODEX_README_START_HERE.md`
4. This bundle's `01_MASTERPLAN_UIOS_PROPERTY_SAAS.md`
5. This bundle's `02_PRD_UIOS_PROPERTY_COMMAND_CENTER.md`
6. Slice-relevant documents only

## Documents in this bundle

| File | Purpose |
|---|---|
| `00_CODEX_README_START_HERE.md` | Mandatory boot rules, repo assumptions, no-go rules, and first implementation path |
| `01_MASTERPLAN_UIOS_PROPERTY_SAAS.md` | Strategic masterplan, market positioning, moat, rollout model, pricing model |
| `02_PRD_UIOS_PROPERTY_COMMAND_CENTER.md` | Product requirements document with personas, modules, requirements, metrics |
| `03_ARCHITECTURE_ENTERPRISE_SAAS.md` | SaaS architecture, services, data flow, tenancy, control plane |
| `04_INFRASTRUCTURE_AND_DEPLOYMENT.md` | Cloud/local/hybrid infrastructure, deployment, environments, backup, observability |
| `05_DATA_MODEL_AND_DATABASE.md` | Multi-tenant database schema and entity relationships |
| `06_API_INTEGRATIONS_AND_WABA.md` | WABA, Meta Ads, IG, website, portal, import, and API integration specs |
| `07_COMPETITOR_ANALYSIS_CLOSIO_RESPOND_SLEEKFLOW_CEKAT.md` | Closio/read competitor analysis and differentiation plan |
| `08_SECURITY_PRIVACY_COMPLIANCE.md` | Security, privacy, audit, tenant isolation, data retention, PDPA-style controls |
| `09_PRICING_AND_GTM_FOR_AGENCIES.md` | Pricing ladder, pilot packages, enterprise rollout, GTM sales scripts |
| `10_IMPLEMENTATION_ROADMAP_AND_CODEX_SLICES.md` | Build roadmap with bounded Codex slices and acceptance checks |
| `11_TESTING_QA_ACCEPTANCE_CRITERIA.md` | Test strategy, safety regression, QA plan, launch gates |
| `12_OPERATIONS_RUNBOOK_AND_SUPPORT.md` | Support, onboarding, data QA, incident response, customer success |
| `13_UI_UX_SPEC_AGENT_MANAGER_HQ.md` | Agent, branch manager, HQ, mobile, and command-center UX specs |
| `14_AI_COPILOT_AND_GUARDRAILS.md` | AI copilot, reply coaching, recommendation engine, safety and evaluation |

## What this product is

**UIOS Property Command Center** is not a generic CRM. It is a property-company operating layer for Indonesian agencies and developer sales teams:

- captures and stages leads from WABA, Instagram, website, Meta lead CSV, and supervised import;
- manages listings, buyer requests, survey follow-ups, and branch/agent activity;
- matches buyers to listings with area, budget, spec, KPR, and sold-comps evidence;
- surfaces under-market or review-worthy property candidates;
- gives agents a daily action board and managers a leakage dashboard;
- supports AI drafting and coaching without hidden autonomous client messaging.

## Primary competitive position

Closio Estate already claims real estate CRM, lead capture, lead distribution, property matching, AI follow-up, analytics, website sync, mobile apps, and Indonesian agency positioning. UIOS must therefore compete on **depth of property intelligence**, not only CRM/inbox UX.

UIOS's differentiation:

1. Broker-group listing/request ingestion and audit lineage.
2. Duplicate/repost/price-change intelligence.
3. Sold-comps and deal-radar decision support.
4. Local area taxonomy, nearby/fallback search, land-price analytics.
5. Conservative human-safe WABA workflow for high-value property deals.
6. Agent/branch/HQ revenue-leak dashboard.
7. Property-specific AI copilot with explainable recommendations.

## Non-Negotiable Guardrails

These rules are inherited from UIOS and must remain true in every implementation slice:

1. **No hidden autonomous outbound.** The system may draft, rank, summarize, recommend, queue, and notify. It must not send client-facing outbound messages without explicit operator-approved policy and auditable human action.
2. **Human-approved WABA behavior.** WABA manual send may exist, but it must be gated by operator token, explicit manual action, WABA policy checks, audit log, do-not-contact protection, and message-window/template rules.
3. **Local-first lineage remains valuable.** The SaaS edition may become cloud-hosted, but every data mutation still needs traceable lineage, backup/restore behavior, audit artifacts, and safe rollback.
4. **Property-only productization.** For company SaaS, remove affiliate, insurance, trading, and luggage from the product surface. They stay in the private UIOS master system, not in the agency product.
5. **No scraping or unofficial WhatsApp access.** Enterprise lead intake must use official WABA/Meta paths. WhatsApp/Telegram export ingestion can be used as supervised backfill/import, not as a stealth automation channel.
6. **No valuation guarantee.** Sold-comps, land-price, below-market, and deal-radar outputs are decision support only. They are not legal appraisal, not guaranteed market value, and must remain explainable.
7. **Fail closed.** Missing configuration, missing tenant identity, stale imports, invalid action ledgers, unknown schemas, conflicting listing evidence, or failed policy checks must block writes/sends rather than guessing.
8. **Codex must preserve existing runtime boundaries.** Do not mutate production CSVs, WABA files, approval queue, or runtime configs unless the implementation slice explicitly says to and requires dry-run + backup + acceptance checks.
