# AGENTS.md

## Purpose

This repository is the greenfield productized SaaS version of the local UIOS Property CRM / Command Center:

**UIOS Property Command Center SaaS**

The existing local UIOS runtime remains the reference system only:

`/Users/hanschristavian/unified-income-os`

Do not mutate, rewrite, delete, restart, or repair that reference repo unless Hans explicitly asks for that exact action. This SaaS repo owns all new code and documentation.

## Operating Law

1. Human-approved outbound only.
   - AI may summarize, classify, rank, draft, and recommend.
   - AI must not send WhatsApp, email, Telegram, Instagram, or any client-facing message autonomously.
   - Outbound candidates must remain drafts, approval items, or explicit manual operator actions.

2. No unofficial WhatsApp scraping.
   - No WhatsApp Web scraping.
   - No private WhatsApp database/API access.
   - No clear-chat automation.
   - No contact-client automation.
   - Official WABA webhook intake is allowed as a future enterprise channel.
   - WhatsApp export ingestion is supervised import/backfill only.

3. Existing UIOS runtime is read-only reference.
   - Do not kill tmux sessions.
   - Do not restart Cloudflare tunnels.
   - Do not restart WABA webhook servers.
   - Do not restart Telegram bots.
   - Do not restart dashboards.
   - Do not mutate production CSVs in `/Users/hanschristavian/unified-income-os`.

4. Fail closed.
   - Missing config blocks live integrations.
   - Missing secrets block live integrations.
   - Missing approval blocks outbound.
   - Missing tenant context blocks data access.
   - Missing source evidence lowers confidence or blocks decisions.

5. No secrets in repo.
   - Use `.env.example`.
   - Never commit real WABA, Meta, database, OpenAI, Anthropic, Telegram, or customer tokens.

6. Every meaningful mutation needs an audit path.
   - Lead created or updated.
   - Listing imported or updated.
   - Buyer request created.
   - Match accepted or rejected.
   - Draft generated.
   - Approval accepted or rejected.
   - Future WABA send attempt.
   - Task completed.
   - Role or permission changed.

7. Prefer small slices.
   - Inspect first.
   - Add tests with the change.
   - Keep modules thin and documented.
   - Avoid wide rewrites unless a proven bug demands them.

## Standard Commands

```bash
make boot-check
make test
make seed-demo
make dev
```

`make boot-check` is allowed to report missing local dependencies such as Docker, FastAPI, SQLAlchemy, Alembic, or pytest. Missing dependencies must be explicit; silent fallback is not acceptable for live integrations.

## Development Rules

- Run tests before the final answer.
- Use deterministic matching and parsing for the MVP.
- Keep AI copilot behavior draft-only until explicitly authorized otherwise.
- Keep WABA receive-only in MVP.
- Every code change must be testable.
- If live integration credentials are missing, return a blocked reason and do not attempt the integration.
- Do not add payment, live LLM calls, real Meta API calls, or WABA send endpoints in the MVP without a new explicit slice.

