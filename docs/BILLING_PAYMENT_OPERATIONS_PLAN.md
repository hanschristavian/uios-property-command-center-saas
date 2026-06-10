# Billing / Payment Operations Plan

Date: 2026-05-31

Status: Template only. Billing provider integration is not implemented.

## Purpose

This plan defines the manual billing/payment operating model required before a paid branch pilot.

It does not add Stripe, Xendit, bank integration, invoices, tax automation, or payment collection code.

## Offer Structure

Reference packages:

| Package | Implementation | Monthly maintenance | Notes |
|---|---:|---:|---|
| Friendly demo | Rp0 | Rp0 | Relationship discovery only |
| Paid diagnostic pilot | Rp35M-50M | TBD | Smaller limited-scope option |
| Branch pilot target | Rp75M | Rp10M-15M/month | 1 branch, 5-15 agents |
| Regional | Rp150M-300M | Rp20M-50M/month | Multi-branch |
| Enterprise | Rp350M-750M+ | Rp50M-150M/month | Custom |

## Required Commercial Decisions

Before paid pilot:

- invoice issuer/legal entity;
- bank/payment rail;
- payment terms;
- tax/VAT handling;
- cancellation/refund policy;
- pilot start/end dates;
- maintenance start date;
- support scope;
- data processing scope;
- renewal path.

## Manual Billing Flow

1. Confirm paid pilot scope and pricing in writing.
2. Confirm legal entity and billing contact.
3. Issue invoice outside the SaaS app.
4. Record payment status in the implementation tracker.
5. Enable paid pilot only after payment or written approval to start.
6. Keep SaaS subscription state aligned manually until billing provider integration exists.

## SaaS Control Plane Boundary

The current SaaS control plane tracks:

- subscription plan/status;
- seat assignment;
- branch usage;
- WABA config state;
- routing and sessions.

It does not collect payment.

Do not label a tenant as paid purely because a local subscription row exists. Payment evidence must live in the commercial tracker or accounting system.

## Evidence Required For Paid Pilot Gate

The gate requires:

- final quoted package;
- signed proposal or written acceptance;
- invoice/payment operating owner;
- payment status evidence;
- support and DPA linkage.

## Billing Provider Later

Future billing integration may include:

- invoice object model;
- payment status webhook;
- Xendit/Stripe integration;
- tax fields;
- subscription renewal workflow.

Those are intentionally out of this slice.

