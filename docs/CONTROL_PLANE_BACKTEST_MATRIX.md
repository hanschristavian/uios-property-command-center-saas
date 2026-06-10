# Commercial Control Plane Backtest Matrix

Date: 2026-05-31

Scope: Slice 12.5 validates the KAIROS commercial control-plane foundation added in Slice 12. This is a backtest and security-gap audit, not a new feature sprint.

Current supported verdict: `FRIENDLY_PILOT_READY`

Paid-pilot verdict: still blocked by production auth/RBAC, staging operations, monitoring alerts, named support owners, DPA/data policy, and billing/payment.

## Matrix

| Feature | Risk | Test coverage | Current status | Gap | Decision |
|---|---|---|---|---|---|
| Super admin requires `X-Platform-Admin-Id` | Tenant takeover if platform routes accept normal branch headers | `test_super_admin_control_plane.py`, `test_control_plane_backtest_matrix.py` | PASS | Dev-header-only, not production auth | Keep for friendly pilot; block paid pilot until real platform auth/RBAC. |
| Invalid platform admin fails | Support access abuse | `test_control_plane_backtest_matrix.py` | PASS | Production admin identity provider not wired | Document in auth/RBAC gap. |
| Super admin lists orgs/branches/subscriptions | Commercial ops needs tenant visibility | `test_super_admin_control_plane.py`, backtest script route registration | PASS | UI is read-heavy shell; create/edit workflows remain API/back-office first | Accept for friendly pilot. |
| Support access requires reason | Undocumented customer-data access | `test_super_admin_control_plane.py`, `test_control_plane_backtest_matrix.py` | PASS | Needs paid-pilot support owner and escalation process | Keep audited support access only. |
| Support access writes event and audit | Missing investigation trail | `test_super_admin_control_plane.py`, `test_control_plane_backtest_matrix.py` | PASS | Retention policy needs paid-pilot DPA | Keep as mandatory. |
| Normal branch user cannot call super-admin routes | Privilege escalation | `test_super_admin_control_plane.py`, `test_control_plane_backtest_matrix.py` | PASS | Route still uses dev header auth foundation | Block paid pilot until production auth. |
| Subscription plan exists | Seat assignment cannot enforce capacity | `test_subscription_seats.py`, `test_control_plane_backtest_matrix.py` | PASS | Billing provider plan mapping not implemented | Friendly pilot can use internal plan records. |
| Branch subscription exists | Branch cannot be licensed independently | `test_subscription_seats.py`, `test_control_plane_backtest_matrix.py` | PASS | Billing lifecycle not automated | Keep manual commercial ops. |
| 5-seat subscription blocks 6th agent | Over-allocation and pricing leakage | `test_subscription_seats.py`, `test_control_plane_backtest_matrix.py` | PASS | Production account sharing still needs auth enforcement | Block paid pilot until auth/session enforcement. |
| Disabled/released seat frees slot | Admin cannot recover capacity | `test_subscription_seats.py`, `test_control_plane_backtest_matrix.py` | PASS | UI actions are still minimal | Accept. |
| Suspended subscription blocks new seat assignment | Non-paying or blocked tenant can keep growing | `test_subscription_seats.py`, `test_control_plane_backtest_matrix.py` | PASS | Billing provider suspension not integrated | Manual suspension is enough for friendly pilot. |
| Seat changes audited | No commercial audit trail | `test_subscription_seats.py`, `test_control_plane_backtest_matrix.py` | PASS | Audit retention policy needs paid-pilot DPA | Keep mandatory. |
| Org A cannot access Org B subscription | Cross-tenant leakage | `test_subscription_seats.py`, `test_control_plane_backtest_matrix.py` | PASS | Production auth still needed | Keep tenant filters. |
| Branch manager sees own branch subscription/WABA/routing/sessions | Branch admin demo needs real control plane | `test_control_plane_backtest_matrix.py`, frontend build, Playwright control smoke | PASS | Role model is basic | Friendly pilot OK. |
| Branch manager cannot see other branch data | Cross-branch leakage | `test_session_device_control.py`, `test_waba_branch_config.py`, `test_control_plane_backtest_matrix.py` | PASS | More granular branch permissions still needed for paid pilot | Keep branch guard. |
| Agent cannot access branch-admin management APIs | Agent privilege escalation | `_require_branch_admin` plus focused tests | PASS_FOR_CURRENT_ROUTES | Needs production auth/session middleware to identify real users | Document paid-pilot gap. |
| Missing tenant/branch fails closed | Accidental org-wide actions | `test_control_plane_backtest_matrix.py`; existing tenancy tests | PASS | Some read-only summary endpoints can operate with org context only by design | Accept with route-specific policy. |
| Login creates session | Device control cannot operate | `test_session_device_control.py`, `test_control_plane_backtest_matrix.py` | PASS | Dev login only | Production auth required. |
| Second login revokes first session | Account sharing/device drift | `test_session_device_control.py`, `test_control_plane_backtest_matrix.py` | PASS | Revocation enforcement must move into middleware | Block paid pilot until enforced. |
| Force logout revokes session | Manager cannot remove stale device | `test_session_device_control.py`, `test_control_plane_backtest_matrix.py` | PASS | UI action remains basic | Accept. |
| Revoked session is not active | Stale session remains usable | `test_session_device_control.py`, `test_control_plane_backtest_matrix.py` | PASS_FOUNDATION | Runtime request auth does not yet validate session token | Production auth/RBAC gap. |
| Login event written | Missing security audit | `test_session_device_control.py`, `test_control_plane_backtest_matrix.py` | PASS | Retention/alerting policy not implemented | Block paid pilot until monitoring policy is live. |
| Unknown device policy documented | Unknown devices silently accepted | `docs/AUTH_RBAC_PRODUCTION_GAP.md` | DOCUMENTED_GAP | No OTP/approval yet | Next recommended slice. |
| Dev-header limitation documented | False production security claim | `docs/AUTH_RBAC_PRODUCTION_GAP.md`, `README.md`, `docs/PAID_BRANCH_PILOT_GATE.md` | PASS | Must not sell as production auth | Keep verdict capped at friendly pilot. |
| WABA `phone_number_id` maps to correct org/branch | Inbound messages could land in wrong tenant | `test_waba_branch_config.py`, `test_control_plane_backtest_matrix.py` | PASS | Live Meta signature verification is future work | Receive-only friendly pilot OK. |
| Unknown `phone_number_id` fails closed | Orphan inbound events could pollute data | `test_waba_branch_config.py`, `test_control_plane_backtest_matrix.py` | PASS | Manual resolution queue could be added later | Accept. |
| `outbound_enabled` remains false | Unauthorized WABA send | `test_waba_branch_config.py`, `test_control_plane_backtest_matrix.py`, route scans | PASS | Manual send is out of scope | Keep disabled. |
| No WABA send route exists | Unauthorized outbound path | readiness scripts and `run_control_plane_backtest.sh` route safety scan | PASS | None | Non-negotiable. |
| Org A cannot access Org B WABA config | Cross-tenant leakage | `test_waba_branch_config.py`, `test_control_plane_backtest_matrix.py` | PASS | Production auth still needed | Keep tenant filters. |
| Five agents get leads sequentially | Round-robin unfairness | `test_lead_routing_round_robin.py`, `test_control_plane_backtest_matrix.py` | PASS | No advanced weighted routing yet | Accept. |
| Sixth lead returns to first | Round-robin sequence regression | `test_lead_routing_round_robin.py`, `test_control_plane_backtest_matrix.py` | PASS | None | Accept. |
| Disabled agent skipped | Lead routed to inactive seat | `test_lead_routing_round_robin.py`, `test_control_plane_backtest_matrix.py` | PASS | None | Accept. |
| No active seat agent skipped | Unlicensed user gets leads | `test_lead_routing_round_robin.py`, `test_control_plane_backtest_matrix.py` | PASS | Auth/account sharing remains separate | Accept. |
| Unavailable agent skipped | Leads routed to away agent | `test_lead_routing_round_robin.py`, `test_control_plane_backtest_matrix.py` | PASS | Availability UI remains minimal | Accept. |
| No eligible agent creates unassigned event | Silent routing failure | `test_lead_routing_round_robin.py` | PASS | Manager alerting is future monitoring work | Keep visible in metrics. |
| Assignment event written | Missing routing audit | `test_lead_routing_round_robin.py`, `test_control_plane_backtest_matrix.py` | PASS | None | Accept. |
| Lead owner/conversation assignment represented | Manager needs route evidence | `LeadAssignmentEvent` stores lead/conversation/agent IDs | PASS_FOR_MVP | Conversation row does not carry assigned_agent_id; assignment event is source of truth | Intentional DB design for now. |
| Leads assigned per agent | Manager performance needs workload | `test_agent_performance_metrics.py`, `test_control_plane_backtest_matrix.py` | PASS | Advanced SLA is future | Accept. |
| Open leads per agent | Workload visibility | `test_agent_performance_metrics.py` | PASS | None | Accept. |
| First assignment time | SLA baseline | `PerformanceMetricsService.routing_metrics` | PASS | More labels can be added later | Accept. |
| First draft time, not sent-reply time | Avoid fake send metric | `test_agent_performance_metrics.py`, `test_control_plane_backtest_matrix.py` | PASS | Real sent-reply time is blocked until manual-send slice | Keep no fake send metric. |
| Overdue follow-ups | Leakage visibility | `test_agent_performance_metrics.py` | PASS | More SLA thresholds future | Accept. |
| Actions done/snoozed/nurtured/suppressed | Action cadence visibility | `PerformanceMetricsService._action_metrics` | PASS | UI summary can mature later | Accept. |
| Unassigned lead count | Routing failure visibility | `test_agent_performance_metrics.py`, routing tests | PASS | Alerting future | Accept. |
| `/super-admin` loads | Control-plane demo page unavailable | `apps/web/e2e/control-plane.spec.ts`, `run_control_plane_backtest.sh` | PASS WHEN SCRIPT PASSES | Manual visual QA still recommended | Keep. |
| `/super-admin/organizations` loads | Tenant registry unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Minimal UI | Accept. |
| `/super-admin/subscriptions` loads | Subscription overview unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Minimal UI | Accept. |
| `/super-admin/usage` loads | Platform usage unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Minimal UI | Accept. |
| `/branch-admin` loads | Branch admin unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Minimal UI | Accept. |
| `/branch-admin/users` loads | Seat overview unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Mutating UI not fully built | Accept for demo shell. |
| `/branch-admin/subscription` loads | Subscription page unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Minimal UI | Accept. |
| `/branch-admin/waba` loads | WABA config page unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Receive-only display only | Accept. |
| `/branch-admin/routing` loads | Routing page unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Minimal UI | Accept. |
| `/branch-admin/sessions` loads | Session page unavailable | Playwright/HTTP smoke | PASS WHEN SCRIPT PASSES | Force logout UI can be improved later | Accept. |
| Pages show blocked/offline states instead of fake success | Misleading demo | Frontend helpers and Playwright no-fake-success assertions | PASS | Human visual QA recommended | Keep. |
| No send endpoint | Client-message safety | readiness, deployment, control-plane route scans | PASS | None | Non-negotiable. |
| No personal WhatsApp QR | Scraping/unofficial API risk | route scans and WABA docs | PASS | None | Non-negotiable. |
| No Meta API | Hidden live integration risk | route/code review scope and no credentials | PASS | Live WABA out of scope | Keep. |
| No live LLM | Draft hallucination/secret risk | docs/tests; no LLM client dependency in workflow | PASS | Future AI requires separate approval | Keep. |
| No scraping | Policy violation | import/backfill remains supervised | PASS | None | Non-negotiable. |
| No secrets | Credential leak | readiness/deployment/control-plane secret scans | PASS | Environment secrets external only | Keep. |
| Old UIOS untouched | Runtime disruption risk | old-UIOS dependency scans; no mutation performed | PASS | None | Non-negotiable. |
| No runtime dependency on old UIOS | Fragile local dependency | readiness/deployment/control-plane scans | PASS | None | Keep package-local ports. |

## Decision

Slice 12.5 may pass as `CONTROL_PLANE_BACKTEST_PASS_WITH_AUTH_LIMITATIONS` when tests, route scans, frontend build, and control-plane UX smoke pass. That is the expected result until production auth/RBAC is implemented.

The commercial control plane is sufficient for a supervised friendly pilot demo. It is not sufficient for a paid branch pilot until the production auth/RBAC gap is closed and the paid pilot gate is satisfied.
