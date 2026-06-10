export type ApiList<T> = {
  data: T[];
  blocked?: boolean;
  blockedReason?: string;
};

export type ApiItem<T> = {
  data: T;
  blocked?: boolean;
  blockedReason?: string;
};

export type Lead = {
  id: string;
  contact_id?: string | null;
  owner_id?: string | null;
  display_name?: string;
  lifecycle_stage?: string;
  status?: string;
  score?: number;
  next_action_at?: string | null;
  notes?: string;
};

export type Listing = {
  id: string;
  title: string;
  area: string;
  price: number;
  property_type: string;
  land_size?: number | null;
  building_size?: number | null;
  bedrooms?: number | null;
  bathrooms?: number | null;
  freshness_status?: string;
  status: string;
  source_message_key?: string | null;
  source_chat?: string | null;
  source_sender?: string | null;
  source_timestamp?: string | null;
  import_batch_id?: string | null;
  source_confidence?: string | null;
  has_raw_post_text?: boolean;
  raw_post_text?: string | null;
  sold_suppression_key?: string | null;
};

export type BuyerRequest = {
  id: string;
  preferred_area?: string;
  budget_min?: number;
  budget_max?: number;
  property_type?: string;
  timeline?: string;
  financing?: string;
  status?: string;
  request_type?: "BUYER" | "RENTER" | "UNKNOWN" | string;
  source_message_key?: string | null;
  source_chat?: string | null;
  source_sender?: string | null;
  source_timestamp?: string | null;
  import_batch_id?: string | null;
  source_confidence?: string | null;
  has_raw_post_text?: boolean;
  raw_post_text?: string | null;
};

export type Task = {
  id: string;
  title: string;
  task_type?: string;
  status?: string;
  due_at?: string | null;
  assigned_user_id?: string | null;
  lead_id?: string | null;
};

export type Match = {
  id: string;
  buyer_request_id: string;
  listing_id: string;
  score: number;
  confidence?: string;
  status?: string;
  explanations?: Record<string, unknown>[] | string[];
  score_breakdown?: { explanations?: string[]; blocked_reasons?: string[] };
};

export type Conversation = {
  id: string;
  channel?: string;
  status?: string;
  triage_status?: string;
  latest_message_at?: string | null;
  messages?: Message[];
  drafts?: MessageDraft[];
};

export type Message = {
  id: string;
  direction: string;
  body: string;
  status?: string;
  created_at?: string;
};

export type Approval = {
  id: string;
  entity_type: string;
  entity_id: string;
  status: string;
  decision_reason?: string | null;
};

export type MessageDraft = {
  id: string;
  conversation_id: string;
  body: string;
  status: string;
  approval_id?: string | null;
};

export type Agent = {
  id: string;
  full_name: string;
  email?: string;
  role_name?: string;
  status?: string;
};

export type ImportJob = {
  id: string;
  import_type?: string;
  source_type?: string;
  status?: string;
  summary?: Record<string, unknown>;
  created_at?: string;
};

export type DealRadarPayload = {
  sections?: Record<string, { listing?: Listing; result?: Record<string, unknown> }[]>;
  summary?: Record<string, number>;
  disclaimer?: string;
};

export type AgentAction = {
  action_id: string;
  action_type?: string;
  entity_type?: string;
  entity_id?: string;
  display_name?: string;
  title?: string;
  priority_sort?: number;
  state?: string;
  due_at?: string | null;
  next_action_at?: string | null;
  branch_id?: string | null;
  owner_id?: string | null;
  blocked_reasons?: string[];
  allowed_actions?: string[];
  why_am_i_seeing_this?: Record<string, unknown>;
};

export type AgentActionsPayload = {
  actions?: AgentAction[];
  summary?: {
    count?: number;
    suppressed_hidden?: number;
    overdue?: number;
    waba_needs_reply?: number;
    generated_at?: string;
  };
};

export type BranchAnalyticsPayload = {
  branch_id?: string | null;
  leads_by_stage?: Record<string, number>;
  overdue_followups?: number;
  survey_tasks?: number;
  approvals_pending?: number;
  waba_needs_reply?: number;
  match_opportunities?: number;
  deal_radar_counts?: Record<string, number>;
  import_quality?: Record<string, number>;
  blocked_items?: string[];
};

export type AgentAnalyticsPayload = {
  agents?: { agent_id: string; agent: string; open_tasks: number; owned_leads: number; status?: string }[];
};

export type AreaAnalyticsPayload = {
  areas?: Record<string, unknown>[];
};

export type PipelineAnalyticsPayload = {
  leads_by_stage?: Record<string, number>;
  leads_by_status?: Record<string, number>;
  listings_by_status?: Record<string, number>;
  buyer_requests_by_status?: Record<string, number>;
};

export type ImportQualityAnalyticsPayload = {
  rows_by_status?: Record<string, number>;
  jobs?: Record<string, unknown>[];
};

export type HqAnalyticsPayload = {
  branch_comparison?: Record<string, unknown>[];
  pipeline?: PipelineAnalyticsPayload;
  areas?: AreaAnalyticsPayload;
};

export type DashboardPayload = {
  branch_id?: string | null;
  leads_by_stage?: Record<string, number>;
  overdue_followups?: Record<string, unknown>[];
  surveys_today?: Record<string, unknown>[];
  agent_workload?: { agent: string; open_tasks: number }[];
  top_match_opportunities?: Record<string, unknown>[];
  blocked_items?: string[];
  branch_comparison?: Record<string, unknown>[];
  pipeline_summary?: DashboardPayload;
  pending_approvals?: number;
  waba_needs_reply?: number;
  leads_by_status?: Record<string, number>;
  latest_waba_inbound?: Record<string, unknown>[];
  leakage_summary?: {
    unowned_leads_count?: number;
    stale_leads_count?: number;
    overdue_followups_count?: number;
    waba_needs_reply_count?: number;
    import_warnings_count?: number;
    unowned_leads?: Record<string, unknown>[];
    stale_leads?: Record<string, unknown>[];
    import_warnings?: Record<string, unknown>[];
  };
  operator_workflow_status?: Record<string, unknown>[];
};

export type SubscriptionSummary = {
  subscription?: Record<string, unknown> | null;
  agent_seat_limit?: number;
  active_agent_seats?: number;
  available_agent_seats?: number;
  seat_policy?: string;
};

export type WabaBranchConfig = {
  id: string;
  display_name?: string;
  phone_number_id?: string | null;
  phone_display_number?: string | null;
  status?: string;
  inbound_enabled?: boolean;
  outbound_enabled?: boolean;
};

export type BranchPerformancePayload = {
  branch_id?: string | null;
  agents?: Record<string, unknown>[];
  routing?: Record<string, unknown>;
  action_metrics?: Record<string, number>;
  sla_buckets?: Record<string, number>;
  metric_labels?: Record<string, string>;
};
