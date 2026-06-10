# 14 — AI Copilot and Guardrails Specification

Date: 2026-05-21

## AI role

AI in UIOS Property Command Center is not an autonomous salesperson. It is a property-aware assistant that helps agents and managers make better decisions.

Allowed AI tasks:

- summarize conversations;
- extract facts;
- draft replies;
- suggest next question;
- classify intent;
- explain matches;
- produce manager coaching notes;
- flag stale leads;
- generate report summaries.

Forbidden by default:

- autonomous client messaging;
- autonomous negotiation;
- autonomous pricing claims;
- autonomous CRM truth mutation;
- autonomous ad budget changes;
- autonomous bulk campaigns.

## AI use cases

### 1. Reply Coach

Input:

- conversation summary;
- contact facts;
- buyer request;
- listing shortlist;
- last action;
- desired goal.

Output:

- suggested reply;
- explanation;
- missing facts to ask;
- risk flags;
- review-required flag.

### 2. Lead qualification assistant

Extract:

- intent;
- budget;
- area;
- property type;
- KPR/cash;
- timeline;
- spouse/family cues;
- survey readiness.

Rules:

- low confidence = missing field;
- no guessing;
- preserve raw evidence.

### 3. Match explanation assistant

Input deterministic match candidates.

Output:

- why listing fits;
- warnings;
- suggested shortlist order;
- draft recommendation message.

AI cannot invent listings.

### 4. Manager coaching assistant

Input:

- agent overdue stats;
- lead outcomes;
- conversation summaries;
- WABA pending review;
- survey misses.

Output:

- coaching note;
- specific agent actions;
- likely bottleneck;
- recommended next operating fix.

### 5. Weekly leak report

Summarize:

- biggest leak;
- affected leads/agents;
- recommended fix;
- metrics to monitor;
- blocked items.

## Prompt contract

Every prompt must include:

```json
{
  "tenant_id": "...",
  "context_type": "reply_draft|match_explanation|manager_coaching|weekly_report",
  "allowed_actions": ["draft", "summarize", "recommend"],
  "forbidden_actions": ["send", "commit_crm_truth", "change_budget", "negotiate_autonomously"],
  "known_facts": {},
  "missing_fields": [],
  "source_evidence_ids": [],
  "policy": {},
  "output_schema": {}
}
```

## Output schema for reply draft

```json
{
  "draft_text": "string",
  "language": "id-ID",
  "goal": "qualify|follow_up|survey|objection|recommendation",
  "facts_used": ["..."],
  "missing_facts": ["..."],
  "risk_flags": ["..."],
  "requires_human_review": true,
  "client_outbound_sent": false,
  "recommended_next_action": "string"
}
```

## Safety filters

Before showing AI draft:

- strip unsupported price guarantees;
- flag claims about sold comps/valuation;
- block unsupported legal/financial guarantees;
- ensure no promise that listing is available unless source fresh;
- ensure no auto-send directive;
- enforce max length;
- require review flag.

## Evaluation

Metrics:

- draft accepted rate;
- draft edited rate;
- draft rejected rate;
- hallucinated fact rate;
- missing fact rate;
- user feedback score;
- outcome after draft;
- safety block rate.

Feedback table:

- draft_id;
- user_id;
- contact_id;
- accepted/edited/rejected;
- edited_text hash/preview;
- outcome;
- reason;
- created_at.

## Retrieval/context

Use deterministic data first:

- contact facts;
- conversation summary;
- buyer request;
- matching listings;
- recent actions;
- sold-comps evidence if relevant;
- templates.

Do not include entire raw files in prompt. Use bounded context.

## AI provider model

Support configurable providers:

- local model;
- OpenAI/Anthropic/etc;
- other local endpoint.

Provider must be abstracted. Do not hardcode one vendor into core logic.

## Cost control

- quota per org;
- quota per user;
- cache repeated summaries;
- batch weekly reports;
- use deterministic templates where enough;
- do not use AI for simple rule-based parsing when deterministic parser works.

## AI risk register

| Risk | Control |
|---|---|
| Hallucinated listing | only allow IDs from match set |
| Wrong price | quote source price and age; show warning |
| Unauthorized send | no send path from AI output |
| Overconfident valuation | disclaimer and confidence label |
| Data leakage | tenant-scoped retrieval |
| Prompt injection from chat text | treat raw chat as untrusted data |
| Cost spike | quotas/rate limits |

## AI acceptance criteria

- every output is review-only;
- no direct WABA send;
- missing facts remain missing;
- source ids included;
- unsafe claims blocked;
- feedback can be saved;
- prompt version logged;
- tenant isolation tested.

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
