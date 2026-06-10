# Control Plane UX Smoke

Date: 2026-05-31

Scope: Slice 12.5 smoke coverage for the commercial control-plane pages added in Slice 12.

## Routes

| Route | Expected heading | Safety expectation | Smoke method | Status |
|---|---|---|---|---|
| `/super-admin` | KAIROS Super Admin | No send/QR controls; tenant health and outbound disabled copy visible | Playwright if available, HTTP route fallback otherwise | Covered by `apps/web/e2e/control-plane.spec.ts` and `scripts/run_control_plane_backtest.sh` |
| `/super-admin/organizations` | Organizations | No fake success copy; API blocked state allowed | Playwright/HTTP | Covered |
| `/super-admin/subscriptions` | Subscriptions | Seat/subscription overview only; no billing claim | Playwright/HTTP | Covered |
| `/super-admin/usage` | Platform Usage | Usage summary only; no paid-pilot claim | Playwright/HTTP | Covered |
| `/branch-admin` | Branch Admin | Receive-only WABA and routing summary; no send control | Playwright/HTTP | Covered |
| `/branch-admin/users` | Branch Users | Seat capacity display; no fake mutation success | Playwright/HTTP | Covered |
| `/branch-admin/subscription` | Branch Subscription | Branch seat summary; no billing collection | Playwright/HTTP | Covered |
| `/branch-admin/waba` | Branch WABA Config | Receive-only, no personal WhatsApp QR, outbound disabled | Playwright/HTTP | Covered |
| `/branch-admin/routing` | Lead Routing | Routing visibility only; no auto-send | Playwright/HTTP | Covered |
| `/branch-admin/sessions` | Branch Sessions | Session-control foundation; no client messaging | Playwright/HTTP | Covered |

## Current Smoke Harness

- Browser spec: `apps/web/e2e/control-plane.spec.ts`
- Runner: `scripts/run_control_plane_backtest.sh`
- Latest generated result: `results/control_plane_backtest/latest.md`
- Latest observed runner status: `CONTROL_PLANE_BACKTEST_PASS_WITH_AUTH_LIMITATIONS`
- Latest observed UX smoke status: Playwright control-plane smoke passed with browser automation enabled.

The runner starts a temporary API and Next.js web server when needed. If Playwright and a browser runtime are available, it runs the control-plane spec. If the browser runtime is unavailable, it falls back to HTTP route smoke and records that manual browser QA remains required.

## Assertions

The control-plane browser/route smoke asserts:

- route returns/loads successfully;
- expected page heading is visible;
- no Next.js error page or server error marker appears;
- no fake success copy appears;
- no active Send, Auto-send, Send Message, Kirim, WhatsApp QR, or QR scan control appears;
- WABA config page states receive-only / outbound-disabled safety language.

## Limitation

This smoke test verifies page availability and safety copy. It does not prove production auth/RBAC because production auth is not implemented yet. See `docs/AUTH_RBAC_PRODUCTION_GAP.md`.
