import type {
  Agent,
  AgentActionsPayload,
  AgentAnalyticsPayload,
  ApiItem,
  ApiList,
  Approval,
  AreaAnalyticsPayload,
  BranchAnalyticsPayload,
  BranchPerformancePayload,
  BuyerRequest,
  Conversation,
  DashboardPayload,
  DealRadarPayload,
  HqAnalyticsPayload,
  ImportJob,
  ImportQualityAnalyticsPayload,
  Lead,
  Listing,
  Match,
  PipelineAnalyticsPayload,
  SubscriptionSummary,
  Task
} from "./types";

const API_URL =
  typeof window === "undefined"
    ? process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
    : process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const devHeaders = {
  "Content-Type": "application/json",
  "X-Organization-Id": process.env.NEXT_PUBLIC_DEV_ORG_ID || "00000000-0000-0000-0000-000000000001",
  "X-Actor-Id": process.env.NEXT_PUBLIC_DEV_ACTOR_ID || "00000000-0000-0000-0000-000000000101",
  "X-Branch-Id": process.env.NEXT_PUBLIC_DEV_BRANCH_ID || "00000000-0000-0000-0000-000000000011"
};

export const platformHeaders = {
  "Content-Type": "application/json",
  "X-Platform-Admin-Id": process.env.NEXT_PUBLIC_PLATFORM_ADMIN_ID || "00000000-0000-0000-0000-000000000901"
};

async function getJson<T>(path: string, fallback: T): Promise<T> {
  try {
    const response = await fetch(`${API_URL}${path}`, { headers: devHeaders, credentials: "include", cache: "no-store" });
    if (!response.ok) {
      return { ...(fallback as object), blocked: true, blockedReason: `api_http_${response.status}` } as T;
    }
    return (await response.json()) as T;
  } catch {
    return { ...(fallback as object), blocked: true, blockedReason: "api_unavailable" } as T;
  }
}

async function getJsonWithHeaders<T>(path: string, headers: Record<string, string>, fallback: T): Promise<T> {
  try {
    const response = await fetch(`${API_URL}${path}`, { headers, credentials: "include", cache: "no-store" });
    if (!response.ok) {
      return { ...(fallback as object), blocked: true, blockedReason: `api_http_${response.status}` } as T;
    }
    return (await response.json()) as T;
  } catch {
    return { ...(fallback as object), blocked: true, blockedReason: "api_unavailable" } as T;
  }
}

export async function postJson<T>(path: string, body: Record<string, unknown> = {}, fallback: T): Promise<T> {
  try {
    const response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: devHeaders,
      body: JSON.stringify(body),
      credentials: "include",
      cache: "no-store"
    });
    if (!response.ok) {
      return { ...(fallback as object), blocked: true, blockedReason: `api_http_${response.status}` } as T;
    }
    return (await response.json()) as T;
  } catch {
    return { ...(fallback as object), blocked: true, blockedReason: "api_unavailable" } as T;
  }
}

export function apiBlockedMessage(payload: { blocked?: boolean; blockedReason?: string }): string | undefined {
  return payload.blocked ? payload.blockedReason || "api_unavailable" : undefined;
}

export async function loginWithPassword(email: string, password: string, organizationId?: string, branchId?: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJson<ApiItem<Record<string, unknown>>>("/auth/login", { email, password, organization_id: organizationId || devHeaders["X-Organization-Id"], branch_id: branchId || devHeaders["X-Branch-Id"] }, { data: {}, blocked: false });
}

export async function verifyMfaLogin(challengeToken: string, code: string, recoveryCode?: string, branchId?: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJson<ApiItem<Record<string, unknown>>>(
    "/auth/mfa/verify-login",
    { challenge_token: challengeToken, code, recovery_code: recoveryCode, branch_id: branchId || devHeaders["X-Branch-Id"] },
    { data: {}, blocked: false }
  );
}

export async function getCurrentSession(): Promise<ApiItem<Record<string, unknown>>> {
  return getJson<ApiItem<Record<string, unknown>>>("/auth/session", { data: {}, blocked: false });
}

export async function getCsrfToken(): Promise<ApiItem<{ csrf_token?: string }>> {
  return getJson<ApiItem<{ csrf_token?: string }>>("/auth/csrf", { data: {}, blocked: false });
}

export async function logoutWithCookie(csrfToken?: string): Promise<ApiItem<Record<string, unknown>>> {
  const headers = csrfToken ? { ...devHeaders, "X-CSRF-Token": csrfToken } : devHeaders;
  try {
    const response = await fetch(`${API_URL}/auth/logout`, {
      method: "POST",
      headers,
      credentials: "include",
      cache: "no-store"
    });
    if (!response.ok) {
      return { data: {}, blocked: true, blockedReason: `api_http_${response.status}` };
    }
    return (await response.json()) as ApiItem<Record<string, unknown>>;
  } catch {
    return { data: {}, blocked: true, blockedReason: "api_unavailable" };
  }
}

async function postJsonWithCsrf<T>(path: string, body: Record<string, unknown> = {}, fallback: T): Promise<T> {
  const csrf = await getCsrfToken();
  const csrfToken = csrf.data?.csrf_token;
  return postJsonWithHeaders(path, { ...devHeaders, ...(csrfToken ? { "X-CSRF-Token": csrfToken } : {}) }, body, fallback);
}

async function postJsonWithHeaders<T>(path: string, headers: Record<string, string>, body: Record<string, unknown> = {}, fallback: T): Promise<T> {
  try {
    const response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers,
      body: JSON.stringify(body),
      credentials: "include",
      cache: "no-store"
    });
    if (!response.ok) {
      return { ...(fallback as object), blocked: true, blockedReason: `api_http_${response.status}` } as T;
    }
    return (await response.json()) as T;
  } catch {
    return { ...(fallback as object), blocked: true, blockedReason: "api_unavailable" } as T;
  }
}

export function requestPasswordReset(email: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJson<ApiItem<Record<string, unknown>>>("/auth/request-password-reset", { email }, { data: {}, blocked: false });
}

export function confirmPasswordReset(token: string, newPassword: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJson<ApiItem<Record<string, unknown>>>("/auth/confirm-password-reset", { token, new_password: newPassword }, { data: {}, blocked: false });
}

export function getMfaStatus(): Promise<ApiItem<Record<string, unknown>>> {
  return getJson<ApiItem<Record<string, unknown>>>("/auth/mfa/status", { data: {}, blocked: false });
}

export function startMfaSetup(): Promise<ApiItem<Record<string, unknown>>> {
  return postJsonWithCsrf<ApiItem<Record<string, unknown>>>("/auth/mfa/setup/start", {}, { data: {}, blocked: false });
}

export function confirmMfaSetup(code: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJsonWithCsrf<ApiItem<Record<string, unknown>>>("/auth/mfa/setup/confirm", { code }, { data: {}, blocked: false });
}

export function disableMfa(code?: string, recoveryCode?: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJsonWithCsrf<ApiItem<Record<string, unknown>>>("/auth/mfa/disable", { code, recovery_code: recoveryCode }, { data: {}, blocked: false });
}

export function acceptInvite(token: string, password: string, fullName: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJson<ApiItem<Record<string, unknown>>>("/auth/accept-invite", { token, password, full_name: fullName }, { data: {}, blocked: false });
}

export function inviteBranchUser(email: string, roleName: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJsonWithCsrf<ApiItem<Record<string, unknown>>>("/branch-admin/users/invite", { email, role_name: roleName }, { data: {}, blocked: false });
}

export function revokeBranchInvite(inviteId: string): Promise<ApiItem<Record<string, unknown>>> {
  return postJsonWithCsrf<ApiItem<Record<string, unknown>>>(`/branch-admin/invites/${encodeURIComponent(inviteId)}/revoke`, {}, { data: {}, blocked: false });
}

export function getManagerDashboard(): Promise<ApiItem<DashboardPayload>> {
  return getJson<ApiItem<DashboardPayload>>("/dashboard/manager", { data: {}, blocked: false });
}

export function getAgentDashboard(): Promise<ApiItem<DashboardPayload>> {
  return getJson<ApiItem<DashboardPayload>>("/dashboard/agent", { data: {}, blocked: false });
}

export function getAgentActions(): Promise<ApiItem<AgentActionsPayload>> {
  return getJson<ApiItem<AgentActionsPayload>>("/agent/actions/today", { data: { actions: [], summary: {} }, blocked: false });
}

export function postAgentAction(actionId: string, action: "done" | "snooze" | "nurture" | "suppress", body: Record<string, unknown> = {}): Promise<ApiItem<Record<string, unknown>>> {
  return postJson<ApiItem<Record<string, unknown>>>(`/agent/actions/${encodeURIComponent(actionId)}/${action}`, body, { data: {}, blocked: false });
}

export function getHqDashboard(): Promise<ApiItem<DashboardPayload>> {
  return getJson<ApiItem<DashboardPayload>>("/dashboard/hq", { data: {}, blocked: false });
}

export function getLeads(): Promise<ApiList<Lead>> {
  return getJson<ApiList<Lead>>("/leads", { data: [], blocked: false });
}

export function getAgents(): Promise<ApiList<Agent>> {
  return getJson<ApiList<Agent>>("/agents", { data: [], blocked: false });
}

export function getListings(): Promise<ApiList<Listing>> {
  return getJson<ApiList<Listing>>("/listings", { data: [], blocked: false });
}

export function getListing(id: string): Promise<ApiItem<Listing>> {
  return getJson<ApiItem<Listing>>(`/listings/${id}`, { data: { id, title: "", area: "", price: 0, property_type: "", status: "" }, blocked: false });
}

export function getBuyerRequests(): Promise<ApiList<BuyerRequest>> {
  return getJson<ApiList<BuyerRequest>>("/buyer-requests", { data: [], blocked: false });
}

export function getBuyerRequest(id: string): Promise<ApiItem<BuyerRequest>> {
  return getJson<ApiItem<BuyerRequest>>(`/buyer-requests/${id}`, { data: { id }, blocked: false });
}

export function getTasks(): Promise<ApiList<Task>> {
  return getJson<ApiList<Task>>("/tasks", { data: [], blocked: false });
}

export function getMatches(): Promise<ApiList<Match>> {
  return getJson<ApiList<Match>>("/matches", { data: [], blocked: false });
}

export function getConversations(): Promise<ApiList<Conversation>> {
  return getJson<ApiList<Conversation>>("/conversations", { data: [], blocked: false });
}

export function getConversation(id: string): Promise<ApiItem<Conversation>> {
  return getJson<ApiItem<Conversation>>(`/conversations/${id}`, { data: { id }, blocked: false });
}

export function getApprovals(): Promise<ApiList<Approval>> {
  return getJson<ApiList<Approval>>("/approvals", { data: [], blocked: false });
}

export function getImportJobs(): Promise<ApiList<ImportJob>> {
  return getJson<ApiList<ImportJob>>("/imports", { data: [], blocked: false });
}

export function getDealRadar(): Promise<ApiItem<DealRadarPayload>> {
  return getJson<ApiItem<DealRadarPayload>>("/deal-radar", { data: {}, blocked: false });
}

export function getBranchAnalytics(): Promise<ApiItem<BranchAnalyticsPayload>> {
  return getJson<ApiItem<BranchAnalyticsPayload>>("/analytics/branch", { data: {}, blocked: false });
}

export function getHqAnalytics(): Promise<ApiItem<HqAnalyticsPayload>> {
  return getJson<ApiItem<HqAnalyticsPayload>>("/analytics/hq", { data: {}, blocked: false });
}

export function getAgentAnalytics(): Promise<ApiItem<AgentAnalyticsPayload>> {
  return getJson<ApiItem<AgentAnalyticsPayload>>("/analytics/agents", { data: {}, blocked: false });
}

export function getAreaAnalytics(): Promise<ApiItem<AreaAnalyticsPayload>> {
  return getJson<ApiItem<AreaAnalyticsPayload>>("/analytics/areas", { data: {}, blocked: false });
}

export function getPipelineAnalytics(): Promise<ApiItem<PipelineAnalyticsPayload>> {
  return getJson<ApiItem<PipelineAnalyticsPayload>>("/analytics/pipeline", { data: {}, blocked: false });
}

export function getImportQualityAnalytics(): Promise<ApiItem<ImportQualityAnalyticsPayload>> {
  return getJson<ApiItem<ImportQualityAnalyticsPayload>>("/analytics/import-quality", { data: {}, blocked: false });
}

export function getSuperAdminOrganizations(): Promise<ApiList<Record<string, unknown>>> {
  return getJsonWithHeaders<ApiList<Record<string, unknown>>>("/super-admin/organizations", platformHeaders, { data: [], blocked: false });
}

export function getSuperAdminBranches(): Promise<ApiList<Record<string, unknown>>> {
  return getJsonWithHeaders<ApiList<Record<string, unknown>>>("/super-admin/branches", platformHeaders, { data: [], blocked: false });
}

export function getSuperAdminSubscriptions(): Promise<ApiList<Record<string, unknown>>> {
  return getJsonWithHeaders<ApiList<Record<string, unknown>>>("/super-admin/subscriptions", platformHeaders, { data: [], blocked: false });
}

export function getSuperAdminUsage(): Promise<ApiItem<Record<string, unknown>>> {
  return getJsonWithHeaders<ApiItem<Record<string, unknown>>>("/super-admin/usage", platformHeaders, { data: {}, blocked: false });
}

export function getSuperAdminHealth(): Promise<ApiItem<Record<string, unknown>>> {
  return getJsonWithHeaders<ApiItem<Record<string, unknown>>>("/super-admin/health", platformHeaders, { data: {}, blocked: false });
}

export function getBranchSubscription(): Promise<ApiItem<SubscriptionSummary>> {
  return getJson<ApiItem<SubscriptionSummary>>("/branch-admin/subscription", { data: {}, blocked: false });
}

export function getBranchWabaConfigs(): Promise<ApiList<Record<string, unknown>>> {
  return getJson<ApiList<Record<string, unknown>>>("/branch-admin/waba/configs", { data: [], blocked: false });
}

export function getBranchRouting(): Promise<ApiItem<Record<string, unknown>>> {
  return getJson<ApiItem<Record<string, unknown>>>("/branch-admin/routing", { data: {}, blocked: false });
}

export function getBranchSessions(): Promise<ApiList<Record<string, unknown>>> {
  return getJson<ApiList<Record<string, unknown>>>("/branch-admin/sessions", { data: [], blocked: false });
}

export function getBranchInvites(): Promise<ApiList<Record<string, unknown>>> {
  return getJson<ApiList<Record<string, unknown>>>("/branch-admin/invites", { data: [], blocked: false });
}

export function getBranchAuthEmailEvents(): Promise<ApiList<Record<string, unknown>>> {
  return getJson<ApiList<Record<string, unknown>>>("/branch-admin/auth-email-events", { data: [], blocked: false });
}

export function getBranchPerformance(): Promise<ApiItem<BranchPerformancePayload>> {
  return getJson<ApiItem<BranchPerformancePayload>>("/branch-admin/performance", { data: {}, blocked: false });
}

export function getRows(path: string): Promise<ApiList<Record<string, unknown>>> {
  return getJson<ApiList<Record<string, unknown>>>(path, { data: [], blocked: false });
}
