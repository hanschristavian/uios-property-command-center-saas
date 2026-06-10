# Slice 11 UX Smoke Report

Date: 2026-05-23

## Scope

Friendly pilot demo route smoke for the key user-facing pages.

Browser automation status:

- Playwright/browser automation was not available in this Codex session.
- `node_repl` could not import `playwright`.
- Fallback performed: local API health check plus HTTP route smoke against the Next.js app.
- Manual browser QA is still required before showing the demo to a real branch.

## Local Servers Used

Existing port `8000` was occupied by a different `uvicorn main:app` process that returned 404 for `/health`, so it was not used for this smoke.

Clean smoke servers:

- API: `http://127.0.0.1:8010`
- Web: `http://127.0.0.1:3001`
- Web env: `NEXT_PUBLIC_API_URL=http://127.0.0.1:8010`

API health:

```text
GET /health -> 200
outbound_enabled=false
```

## Route Results

Artifact:

- `results/ux_smoke_slice11.tsv`

| Route | HTTP | Body Bytes | Marker | API Block |
|---|---:|---:|---|---|
| `/dashboard` | 200 | 150697 | OK_BODY | no_api_block |
| `/imports` | 200 | 83210 | OK_BODY | no_api_block |
| `/listings` | 200 | 266628 | OK_BODY | no_api_block |
| `/buyer-requests` | 200 | 145654 | OK_BODY | no_api_block |
| `/matches` | 200 | 79686 | OK_BODY | no_api_block |
| `/deal-radar` | 200 | 307757 | OK_BODY | no_api_block |
| `/waba-inbox` | 200 | 111971 | OK_BODY | no_api_block |
| `/approvals` | 200 | 97695 | OK_BODY | no_api_block |
| `/manager` | 200 | 102064 | OK_BODY | no_api_block |
| `/hq` | 200 | 160007 | OK_BODY | no_api_block |

## Safety Observations

- API health reports `outbound_enabled=false`.
- No route smoke page showed server error markers.
- The UX smoke did not require WABA send, Meta API, live LLM, scraping, or secrets.

## Manual Browser QA Still Required

Before a live friendly pilot demo, manually inspect:

- responsive layout at desktop width;
- dashboard action controls;
- import preview/commit controls;
- listing and buyer-request evidence sections;
- match explanation readability;
- deal-radar disclaimer visibility;
- WABA draft/approval copy;
- manager/HQ scanability;
- no visible fake sent state.

