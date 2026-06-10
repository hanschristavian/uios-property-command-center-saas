# Commercial SaaS Control Plane

Date: 2026-05-31

## 1. KAIROS Commercial SaaS Model

UIOS Property Command Center SaaS is moving from friendly-pilot readiness into a KAIROS-hosted multi-tenant product.

KAIROS can host multiple property organizations and branches. Each branch can subscribe to an agent-seat package such as 5, 10, 20, or 50 active agents. The control plane exists so KAIROS can manage tenants, subscriptions, seats, branch access, WABA receive-only configuration, routing, sessions, and tenant health without weakening UIOS operating law.

This slice is a foundation, not a billing or production-auth launch. It does not add payment collection, live WABA send, Meta API calls, live LLM calls, scraping, personal WhatsApp QR, or production SSO.

## 2. Super Admin Model

Platform admins are stored separately from tenant users in `platform_admins`.

Roles:

- `SUPER_ADMIN`: can manage organizations, branches, subscriptions, usage, health, and support access.
- `SUPPORT_ADMIN`: intended for support access after policy hardening.
- `BILLING_ADMIN`: intended for billing/subscription operations after billing integration exists.

Super admin routes require `X-Platform-Admin-Id` in this dev foundation. Missing or inactive platform admin context fails closed.

Support access is explicit:

- it must include a reason;
- it writes `support_access_events`;
- it writes audit logs against the affected organization;
- it is not silent impersonation.

## 3. Branch Owner / Manager Model

Branch owners and managers remain tenant users. They can manage branch-level views:

- users and agent seats;
- active sessions;
- subscription status;
- receive-only WABA config;
- routing rule status;
- performance metrics and leakage.

Branch managers cannot access other organizations. Branch-scoped operations require `X-Organization-Id`, `X-Actor-Id`, and where applicable `X-Branch-Id`.

## 4. Agent Model

Agents work inside the webapp:

- assigned leads;
- conversations;
- action queue;
- draft replies;
- approvals;
- matching and source evidence.

Agents do not connect personal WhatsApp QR sessions. Replies stay webapp draft/approval until a future official WABA send slice is separately approved.

## 5. Subscription And Seat Model

Tables:

- `subscription_plans`
- `subscriptions`
- `agent_seat_assignments`

Seat rules:

- active agent seats cannot exceed `subscriptions.agent_seat_limit`;
- disabled or released seats free capacity;
- suspended subscriptions block new seat assignments;
- every seat assignment, release, disable, suspension, and reactivation is audited;
- branch manager and HQ/admin users are not automatically counted unless they receive active agent seat assignments.

Default plan fixtures are available in the service layer:

- `BRANCH_5`
- `BRANCH_10`
- `BRANCH_20`
- `BRANCH_50`

## 6. WABA Tenant Mapping Model

Table:

- `waba_branch_configs`

`phone_number_id` maps an official WABA phone to `organization_id` and `branch_id`.

MVP behavior:

- inbound/dev-ingest can resolve tenant and branch by `phone_number_id`;
- unknown phone numbers fail closed;
- inbound disabled configs fail closed;
- outbound remains false regardless of config payload;
- no Meta API call is made.

## 7. Why Personal WhatsApp QR Is Rejected

Personal WhatsApp QR would reintroduce unofficial automation risk:

- it depends on WhatsApp Web/private behavior;
- it can blur personal and branch ownership;
- it is harder to audit;
- it can bypass approval and tenant controls.

KAIROS SaaS uses webapp workflows and future official WABA paths only.

## 8. Why Agents Answer Inside Webapp

Agents answer in the webapp so the system can preserve:

- tenant context;
- branch context;
- source evidence;
- approval status;
- audit logs;
- do-not-contact and policy checks;
- manager visibility.

Drafts and approvals are workflow states, not sends.

## 9. Future Official WABA Send Path

A future send slice must be separate and explicit.

Minimum future requirements:

- official WABA only;
- manual operator trigger only;
- approved draft or approved template;
- do-not-contact guard;
- tenant WABA config present;
- credentials present outside repo;
- message-window/template policy;
- audit log for attempt and result;
- fail closed on missing policy/config/approval.

This slice adds no send endpoint.

## 10. Data Model Overview

New tables:

- `subscription_plans`
- `subscriptions`
- `agent_seat_assignments`
- `platform_admins`
- `support_access_events`
- `user_sessions`
- `login_events`
- `waba_branch_configs`
- `lead_routing_rules`
- `lead_assignment_events`
- `agent_availability`

All new business tables are tenant scoped except `platform_admins`. Support access events carry tenant scope and platform admin scope.

Secrets are not stored raw. Session tokens, device fingerprints, IPs, and webhook verify tokens are hashed/placeholders.

## 11. API Overview

Super admin:

- `GET /super-admin/organizations`
- `POST /super-admin/organizations`
- `GET /super-admin/organizations/{organization_id}`
- `GET /super-admin/branches`
- `POST /super-admin/branches`
- `GET /super-admin/subscriptions`
- `POST /super-admin/subscriptions`
- `PATCH /super-admin/subscriptions/{subscription_id}`
- `GET /super-admin/usage`
- `GET /super-admin/health`
- `POST /super-admin/support-access/start`
- `POST /super-admin/support-access/end`

Branch admin:

- `GET /branch-admin/subscription`
- `POST /branch-admin/users/{user_id}/assign-seat`
- `POST /branch-admin/users/{user_id}/release-seat`
- `GET /branch-admin/waba/configs`
- `POST /branch-admin/waba/configs`
- `PATCH /branch-admin/waba/configs/{config_id}`
- `GET /branch-admin/routing`
- `POST /branch-admin/routing/rules`
- `POST /branch-admin/routing/assign-next`
- `GET /branch-admin/sessions`
- `GET /branch-admin/performance`

Session and analytics:

- `GET /sessions/me`
- `GET /admin/branch/sessions`
- `POST /admin/users/{user_id}/force-logout`
- `GET /analytics/agent-performance`
- `GET /analytics/routing`

## 12. UI Overview

New frontend route groups:

- `/super-admin`
- `/super-admin/organizations`
- `/super-admin/subscriptions`
- `/super-admin/usage`
- `/branch-admin`
- `/branch-admin/users`
- `/branch-admin/subscription`
- `/branch-admin/waba`
- `/branch-admin/routing`
- `/branch-admin/sessions`

The UI is intentionally foundational. It shows live API data and blocked/offline states; it does not fake successful writes.

## 13. Security Requirements

- Missing tenant context blocks tenant APIs.
- Missing actor blocks branch/admin writes.
- Missing platform admin blocks super-admin routes.
- Cross-tenant data access remains forbidden.
- Support access requires a reason and audit trail.
- Subscription/seat changes are audited.
- Session revocation is audited through login events and admin audit.
- WABA outbound remains disabled.
- No secrets are stored raw.

## 14. Acceptance Criteria

Slice 12 is accepted when:

- migration and SQLAlchemy models exist for the commercial control-plane tables;
- subscription seat service enforces seat limits and suspension;
- session/device service supports single-active-session and force logout;
- super-admin API foundation exists and fails closed without platform admin context;
- branch WABA config maps `phone_number_id` to tenant branch and remains receive-only;
- round-robin routing respects seats and availability;
- branch performance metrics use first action/draft labels instead of sent-reply claims;
- frontend control-plane pages render API-backed data;
- tests pass;
- no old UIOS repo mutation occurs;
- no send endpoint, Meta API, live LLM, scraping, personal WhatsApp QR, or secrets are added.
