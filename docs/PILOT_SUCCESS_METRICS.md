# Pilot Success Metrics

Date: 2026-05-22

## Pilot verdict ladder

Use these labels:

- `INTERNAL_DEMO_READY`: local demo can show the core workflow with seeded data and clear local blockers.
- `FRIENDLY_PILOT_READY`: one branch can use the system with supervised data and no live outbound.
- `PAID_PILOT_READY`: client onboarding, support, reliability, backups, and WABA policy are ready for a paid branch pilot.
- `NOT_READY`: critical workflow or safety guard is missing.

## Operational goals

Within 45-60 days:

- 90%+ of active leads have `next_action_at`.
- Overdue follow-ups reduced by 50%.
- All inbound WABA messages are triaged daily.
- Buyer-listing matching is used weekly.
- Branch manager can see agent workload.
- Branch dashboard is used daily.
- No outbound happens without approval.
- Import QA rate is tracked.

## Weekly metrics

Track:

- leads created;
- leads with next action;
- leads without owner;
- due actions count;
- action done count;
- action snoozed count;
- action nurtured count;
- action suppressed count;
- repeated handled lead count, target near zero;
- actions with `why_am_i_seeing_this`;
- hot/warm/cold lead distribution;
- overdue follow-ups;
- survey tasks open/completed;
- WABA needs-reply count;
- approvals waiting/approved/rejected;
- buyer requests created;
- buyer requests count;
- renter requests count;
- `UNKNOWN` request type count;
- listings imported;
- match runs;
- matches blocked due to renter/sale mismatch;
- match candidates accepted for follow-up;
- sold comps imported;
- sold comps with fingerprint;
- deal radar under-market candidates;
- import rows valid/warning/duplicate/rejected.

## Quality metrics

Track:

- duplicate phone rate;
- import warning rate;
- rejected row rate;
- imported rows with `source_message_key`;
- imported rows with `source_hash`;
- imported rows with raw source text stored;
- rows missing source evidence;
- duplicate `source_message_key` count;
- unknown area rate;
- missing request type rate;
- insufficient sold-comp evidence count;
- missing owner count;
- stale listing count;
- blocked action count.

## Safety metrics

Must stay true:

- zero autonomous outbound sends;
- outbound sends = 0 in MVP;
- inbound WABA messages summarized;
- deterministic drafts generated;
- drafts approved/rejected;
- zero hidden WhatsApp automation;
- zero unofficial WhatsApp scraping;
- zero live LLM calls in MVP workflows;
- zero secrets committed to repo;
- every meaningful mutation has an audit event.

## Manager acceptance

Branch manager should be able to answer:

- Which leads are leaking today?
- Which agents are overloaded?
- Which inbound WABA messages need review?
- Which buyer requests have match opportunities?
- Which listings look under-market or overpriced relative to sold evidence?
- Which imports need cleanup?
- Which branch metrics improved this week?

## Paid pilot threshold

Do not mark `PAID_PILOT_READY` until:

- Docker/Postgres path is verified end-to-end;
- migrations and seed have run against Postgres;
- backup/restore runbook is tested;
- role/branch user setup is stable;
- support owner and escalation path are defined;
- WABA live-send policy is explicitly out of scope or implemented as a separate approved manual-send module;
- client onboarding checklist is complete.
