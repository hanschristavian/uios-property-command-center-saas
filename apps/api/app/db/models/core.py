from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IdMixin:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class BusinessMixin(IdMixin, TimestampMixin):
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)


class BranchScopedMixin(BusinessMixin):
    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)


class Organization(IdMixin, TimestampMixin, Base):
    __tablename__ = "organizations"
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)


class Branch(BusinessMixin, Base):
    __tablename__ = "branches"
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False)


class User(IdMixin, TimestampMixin, Base):
    __tablename__ = "users"
    organization_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=True, index=True)
    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_phone: Mapped[str | None] = mapped_column(String(40), index=True)
    role_name: Mapped[str] = mapped_column(String(80), default="AGENT", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    password_set_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    auth_status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False, index=True)
    mfa_status: Mapped[str] = mapped_column(String(40), default="DISABLED", nullable=False, index=True)
    mfa_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_totp_secret: Mapped[str | None] = mapped_column(String(128))
    mfa_enabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    mfa_last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)


class Role(BusinessMixin, Base):
    __tablename__ = "roles"
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)


class Permission(BusinessMixin, Base):
    __tablename__ = "permissions"
    code: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)


class OrganizationMembership(BusinessMixin, Base):
    __tablename__ = "organization_memberships"
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    role_name: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False)


class BranchMembership(BranchScopedMixin, Base):
    __tablename__ = "branch_memberships"
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    role_name: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False)


class Contact(BranchScopedMixin, Base):
    __tablename__ = "contacts"
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_phone: Mapped[str | None] = mapped_column(String(40), index=True)
    email: Mapped[str | None] = mapped_column(String(255))
    source: Mapped[str | None] = mapped_column(String(80))
    do_not_contact: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    source_message_key: Mapped[str | None] = mapped_column(String(200), index=True)
    source_chat: Mapped[str | None] = mapped_column(String(255))
    raw_inbound_text: Mapped[str | None] = mapped_column(Text)
    source_hash: Mapped[str | None] = mapped_column(String(64))
    import_batch_id: Mapped[str | None] = mapped_column(String(120), index=True)
    source_confidence: Mapped[str | None] = mapped_column(String(60))
    __table_args__ = (
        Index("ix_contacts_org_source_message_key", "organization_id", "source_message_key"),
        Index("ix_contacts_org_import_batch_id", "organization_id", "import_batch_id"),
    )


class LeadSource(BusinessMixin, Base):
    __tablename__ = "lead_sources"
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_type: Mapped[str] = mapped_column(String(80), nullable=False)


class Lead(BranchScopedMixin, Base):
    __tablename__ = "leads"
    contact_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("contacts.id"), index=True)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), index=True)
    lead_source_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("lead_sources.id"))
    lifecycle_stage: Mapped[str] = mapped_column(String(60), default="NEW", nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="OPEN", nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    next_action_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    notes: Mapped[str | None] = mapped_column(Text)
    source_message_key: Mapped[str | None] = mapped_column(String(200), index=True)
    source_chat: Mapped[str | None] = mapped_column(String(255))
    raw_inbound_text: Mapped[str | None] = mapped_column(Text)
    source_hash: Mapped[str | None] = mapped_column(String(64))
    import_batch_id: Mapped[str | None] = mapped_column(String(120), index=True)
    source_confidence: Mapped[str | None] = mapped_column(String(60))
    __table_args__ = (
        Index("ix_leads_org_owner_status_stage", "organization_id", "owner_id", "status", "lifecycle_stage"),
        Index("ix_leads_org_source_message_key", "organization_id", "source_message_key"),
        Index("ix_leads_org_import_batch_id", "organization_id", "import_batch_id"),
    )


class LeadEvent(BranchScopedMixin, Base):
    __tablename__ = "lead_events"
    lead_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("leads.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON)


class LeadScore(BranchScopedMixin, Base):
    __tablename__ = "lead_scores"
    lead_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("leads.id"), nullable=False, index=True)
    score_type: Mapped[str] = mapped_column(String(80), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[dict | None] = mapped_column(JSON)


class ListingSource(BusinessMixin, Base):
    __tablename__ = "listing_sources"
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_type: Mapped[str] = mapped_column(String(80), nullable=False)


class Listing(BranchScopedMixin, Base):
    __tablename__ = "listings"
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    area: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    price: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    property_type: Mapped[str] = mapped_column(String(80), nullable=False)
    land_size: Mapped[int | None] = mapped_column(Integer)
    building_size: Mapped[int | None] = mapped_column(Integer)
    bedrooms: Mapped[int | None] = mapped_column(Integer)
    bathrooms: Mapped[int | None] = mapped_column(Integer)
    freshness_status: Mapped[str] = mapped_column(String(60), default="FRESH", nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="ACTIVE", nullable=False)
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    source_contact_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("contacts.id"))
    listing_source_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("listing_sources.id"))
    source_message_key: Mapped[str | None] = mapped_column(String(200), index=True)
    source_chat: Mapped[str | None] = mapped_column(String(255))
    source_sender: Mapped[str | None] = mapped_column(String(255))
    source_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_post_text: Mapped[str | None] = mapped_column(Text)
    import_batch_id: Mapped[str | None] = mapped_column(String(120), index=True)
    source_hash: Mapped[str | None] = mapped_column(String(64))
    repost_group_key: Mapped[str | None] = mapped_column(String(200), index=True)
    duplicate_group_key: Mapped[str | None] = mapped_column(String(200), index=True)
    sold_suppression_key: Mapped[str | None] = mapped_column(String(200), index=True)
    source_confidence: Mapped[str | None] = mapped_column(String(60))
    __table_args__ = (
        Index("ix_listings_org_source_message_key", "organization_id", "source_message_key"),
        Index("ix_listings_org_import_batch_id", "organization_id", "import_batch_id"),
        Index("ix_listings_org_repost_group_key", "organization_id", "repost_group_key"),
        Index("ix_listings_org_duplicate_group_key", "organization_id", "duplicate_group_key"),
        Index("ix_listings_org_sold_suppression_key", "organization_id", "sold_suppression_key"),
    )


class ListingVersion(BranchScopedMixin, Base):
    __tablename__ = "listing_versions"
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("listings.id"), nullable=False, index=True)
    version_payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(120))


class ListingContact(BranchScopedMixin, Base):
    __tablename__ = "listing_contacts"
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("listings.id"), nullable=False, index=True)
    contact_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("contacts.id"), nullable=False, index=True)
    relationship_type: Mapped[str] = mapped_column(String(80), nullable=False)


class BuyerRequest(BranchScopedMixin, Base):
    __tablename__ = "buyer_requests"
    contact_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("contacts.id"), index=True)
    budget_min: Mapped[int | None] = mapped_column(BigInteger, index=True)
    budget_max: Mapped[int | None] = mapped_column(BigInteger, index=True)
    preferred_area: Mapped[str | None] = mapped_column(String(160), index=True)
    property_type: Mapped[str | None] = mapped_column(String(80))
    timeline: Mapped[str | None] = mapped_column(String(80))
    financing: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(60), default="OPEN", nullable=False)
    source_message_key: Mapped[str | None] = mapped_column(String(200), index=True)
    source_chat: Mapped[str | None] = mapped_column(String(255))
    source_sender: Mapped[str | None] = mapped_column(String(255))
    source_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_post_text: Mapped[str | None] = mapped_column(Text)
    import_batch_id: Mapped[str | None] = mapped_column(String(120), index=True)
    request_type: Mapped[str] = mapped_column(String(20), default="UNKNOWN", nullable=False)
    source_hash: Mapped[str | None] = mapped_column(String(64))
    duplicate_group_key: Mapped[str | None] = mapped_column(String(200), index=True)
    source_confidence: Mapped[str | None] = mapped_column(String(60))
    __table_args__ = (
        Index("ix_buyer_requests_org_source_message_key", "organization_id", "source_message_key"),
        Index("ix_buyer_requests_org_import_batch_id", "organization_id", "import_batch_id"),
        Index("ix_buyer_requests_org_duplicate_group_key", "organization_id", "duplicate_group_key"),
    )


class BuyerRequestEvent(BranchScopedMixin, Base):
    __tablename__ = "buyer_request_events"
    buyer_request_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("buyer_requests.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON)


class Match(BranchScopedMixin, Base):
    __tablename__ = "matches"
    buyer_request_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("buyer_requests.id"), nullable=False, index=True)
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("listings.id"), nullable=False, index=True)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[str] = mapped_column(String(60), default="medium", nullable=False)
    score_breakdown: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(60), default="CANDIDATE", nullable=False)


class MatchExplanation(BranchScopedMixin, Base):
    __tablename__ = "match_explanations"
    match_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("matches.id"), nullable=False, index=True)
    reason_code: Mapped[str] = mapped_column(String(120), nullable=False)
    details: Mapped[dict | None] = mapped_column(JSON)


class SoldCompSource(BusinessMixin, Base):
    __tablename__ = "sold_comp_sources"
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_type: Mapped[str] = mapped_column(String(80), nullable=False)


class SoldComp(BranchScopedMixin, Base):
    __tablename__ = "sold_comps"
    area: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    sold_price: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    property_type: Mapped[str | None] = mapped_column(String(80))
    land_size: Mapped[int | None] = mapped_column(Integer)
    building_size: Mapped[int | None] = mapped_column(Integer)
    sold_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("sold_comp_sources.id"))
    confidence: Mapped[str] = mapped_column(String(60), default="UNVERIFIED", nullable=False)
    source_message_key: Mapped[str | None] = mapped_column(String(200), index=True)
    source_chat: Mapped[str | None] = mapped_column(String(255))
    source_sender: Mapped[str | None] = mapped_column(String(255))
    source_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_post_text: Mapped[str | None] = mapped_column(Text)
    import_batch_id: Mapped[str | None] = mapped_column(String(120), index=True)
    sold_comp_fingerprint: Mapped[str | None] = mapped_column(String(200), index=True)
    source_listing_id: Mapped[str | None] = mapped_column(String(120))
    source_listing_message_key: Mapped[str | None] = mapped_column(String(200))
    source_confidence: Mapped[str | None] = mapped_column(String(60))
    evidence_type: Mapped[str | None] = mapped_column(String(120))
    valuation_disclaimer_ack: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    __table_args__ = (
        Index("ix_sold_comps_org_source_message_key", "organization_id", "source_message_key"),
        Index("ix_sold_comps_org_import_batch_id", "organization_id", "import_batch_id"),
        Index("ix_sold_comps_org_fingerprint", "organization_id", "sold_comp_fingerprint"),
        Index("ix_sold_comps_org_source_listing_message_key", "organization_id", "source_listing_message_key"),
    )


class ValueCheck(BranchScopedMixin, Base):
    __tablename__ = "value_checks"
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("listings.id"), nullable=False, index=True)
    verdict: Mapped[str] = mapped_column(String(80), nullable=False)
    confidence: Mapped[str] = mapped_column(String(60), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)


class Conversation(BranchScopedMixin, Base):
    __tablename__ = "conversations"
    contact_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("contacts.id"), index=True)
    channel: Mapped[str] = mapped_column(String(40), default="WABA", nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="OPEN", nullable=False)
    latest_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Message(BranchScopedMixin, Base):
    __tablename__ = "messages"
    conversation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("conversations.id"), nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String(20), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    external_message_id: Mapped[str | None] = mapped_column(String(160), index=True)
    status: Mapped[str] = mapped_column(String(60), default="RECEIVED", nullable=False)


class MessageDraft(BranchScopedMixin, Base):
    __tablename__ = "message_drafts"
    conversation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("conversations.id"), nullable=False, index=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="DRAFT", nullable=False, index=True)
    approval_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("approvals.id"), nullable=True)


class WabaAccount(BusinessMixin, Base):
    __tablename__ = "waba_accounts"
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone_number_id: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(60), default="DISABLED", nullable=False)


class WabaEvent(BranchScopedMixin, Base):
    __tablename__ = "waba_events"
    waba_account_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("waba_accounts.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="RECEIVED", nullable=False)


class Task(BranchScopedMixin, Base):
    __tablename__ = "tasks"
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    assigned_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), index=True)
    lead_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("leads.id"), index=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    task_type: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="OPEN", nullable=False)


class Appointment(BranchScopedMixin, Base):
    __tablename__ = "appointments"
    lead_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("leads.id"), index=True)
    assigned_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(60), default="SCHEDULED", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class Approval(BranchScopedMixin, Base):
    __tablename__ = "approvals"
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="WAITING_APPROVAL", nullable=False, index=True)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    decided_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    decision_reason: Mapped[str | None] = mapped_column(Text)


class ApprovalEvent(BranchScopedMixin, Base):
    __tablename__ = "approval_events"
    approval_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("approvals.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON)


class AuditLog(IdMixin, TimestampMixin, Base):
    __tablename__ = "audit_logs"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    before: Mapped[dict | None] = mapped_column(JSON)
    after: Mapped[dict | None] = mapped_column(JSON)
    blocked_reason: Mapped[str | None] = mapped_column(String(160))


class ImportJob(BranchScopedMixin, Base):
    __tablename__ = "import_jobs"
    source_type: Mapped[str] = mapped_column(String(80), nullable=False)
    import_type: Mapped[str] = mapped_column(String(80), default="generic", nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="PENDING", nullable=False)
    summary: Mapped[dict | None] = mapped_column(JSON)
    source_hash: Mapped[str | None] = mapped_column(String(64))
    import_batch_id: Mapped[str | None] = mapped_column(String(120), index=True)
    __table_args__ = (Index("ix_import_jobs_org_import_batch_id", "organization_id", "import_batch_id"),)


class ImportFile(BranchScopedMixin, Base):
    __tablename__ = "import_files"
    import_job_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("import_jobs.id"), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(60), default="STAGED", nullable=False)
    source_hash: Mapped[str | None] = mapped_column(String(64))


class ImportRow(BranchScopedMixin, Base):
    __tablename__ = "import_rows"
    import_file_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("import_files.id"), nullable=False, index=True)
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(60), default="STAGED", nullable=False)
    source_hash: Mapped[str | None] = mapped_column(String(64))
    raw_text: Mapped[str | None] = mapped_column(Text)
    source_message_key: Mapped[str | None] = mapped_column(String(200), index=True)
    row_classification: Mapped[str | None] = mapped_column(String(60))
    parse_confidence: Mapped[str | None] = mapped_column(String(60))
    warnings: Mapped[list | None] = mapped_column(JSON)
    rejected_reason: Mapped[str | None] = mapped_column(Text)
    committed_entity_type: Mapped[str | None] = mapped_column(String(80))
    committed_entity_id: Mapped[str | None] = mapped_column(String(120))
    __table_args__ = (Index("ix_import_rows_org_source_message_key", "organization_id", "source_message_key"),)


class SubscriptionPlan(IdMixin, TimestampMixin, Base):
    __tablename__ = "subscription_plans"
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    included_agent_seats: Mapped[int] = mapped_column(Integer, nullable=False)
    max_branches: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_price_idr: Mapped[int | None] = mapped_column(BigInteger)
    implementation_price_idr: Mapped[int | None] = mapped_column(BigInteger)
    features: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False, index=True)


class Subscription(IdMixin, TimestampMixin, Base):
    __tablename__ = "subscriptions"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    plan_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("subscription_plans.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), default="TRIAL", nullable=False, index=True)
    agent_seat_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    branch_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    renews_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    __table_args__ = (
        Index("ix_subscriptions_org_branch", "organization_id", "branch_id"),
        Index("ix_subscriptions_org_branch_status", "organization_id", "branch_id", "status"),
    )


class AgentSeatAssignment(IdMixin, TimestampMixin, Base):
    __tablename__ = "agent_seat_assignments"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    subscription_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("subscriptions.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False, index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    __table_args__ = (
        Index("ix_agent_seats_org_branch_user", "organization_id", "branch_id", "user_id"),
        Index("ix_agent_seats_subscription_status", "subscription_id", "status"),
    )


class PlatformAdmin(IdMixin, TimestampMixin, Base):
    __tablename__ = "platform_admins"
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role_name: Mapped[str] = mapped_column(String(80), default="SUPPORT_ADMIN", nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False, index=True)


class SupportAccessEvent(IdMixin, Base):
    __tablename__ = "support_access_events"
    platform_admin_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("platform_admins.id"), nullable=False, index=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)


class UserSession(IdMixin, Base):
    __tablename__ = "user_sessions"
    organization_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=True, index=True)
    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    session_token_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    csrf_token_hash: Mapped[str | None] = mapped_column(String(128))
    device_fingerprint_hash: Mapped[str | None] = mapped_column(String(128))
    user_agent: Mapped[str | None] = mapped_column(Text)
    ip_hash: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False, index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    auth_method: Mapped[str] = mapped_column(String(80), default="DEV_HEADER", nullable=False, index=True)
    session_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoke_reason: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (Index("ix_user_sessions_org_branch_user", "organization_id", "branch_id", "user_id"),)


class AuthPasswordResetToken(IdMixin, Base):
    __tablename__ = "auth_password_reset_tokens"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purpose: Mapped[str] = mapped_column(String(80), default="PASSWORD_RESET", nullable=False, index=True)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    ip_hash: Mapped[str | None] = mapped_column(String(128))
    device_fingerprint_hash: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    __table_args__ = (Index("ix_auth_password_reset_tokens_org_user", "organization_id", "user_id"),)


class AuthRateLimitEvent(IdMixin, Base):
    __tablename__ = "auth_rate_limit_events"
    organization_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=True, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    ip_hash: Mapped[str | None] = mapped_column(String(128), index=True)
    device_fingerprint_hash: Mapped[str | None] = mapped_column(String(128), index=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    window_key: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    __table_args__ = (
        Index("ix_auth_rate_limit_email_window", "email", "window_key", "event_type"),
        Index("ix_auth_rate_limit_ip_window", "ip_hash", "window_key", "event_type"),
    )


class AuthMfaRecoveryCode(IdMixin, Base):
    __tablename__ = "auth_mfa_recovery_codes"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    code_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False, index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    __table_args__ = (
        Index("ix_auth_mfa_recovery_codes_org_user_status", "organization_id", "user_id", "status"),
    )


class AuthEmailDeliveryEvent(IdMixin, Base):
    __tablename__ = "auth_email_delivery_events"
    organization_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=True, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True, index=True)
    invite_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("user_invites.id"), nullable=True, index=True)
    token_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("auth_password_reset_tokens.id"), nullable=True, index=True)
    recipient_email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    template_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body_preview: Mapped[str | None] = mapped_column(Text)
    delivery_mode: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    blocked_reason: Mapped[str | None] = mapped_column(Text)
    provider_message_id: Mapped[str | None] = mapped_column(String(255))
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        Index("ix_auth_email_events_org_template_status", "organization_id", "template_type", "status"),
        Index("ix_auth_email_events_user_template", "user_id", "template_type"),
    )


class UserInvite(IdMixin, TimestampMixin, Base):
    __tablename__ = "user_invites"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    invited_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), default="PENDING", nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        Index("ix_user_invites_org_branch_status", "organization_id", "branch_id", "status"),
        Index("ix_user_invites_org_email_status", "organization_id", "email", "status"),
    )


class LoginEvent(IdMixin, Base):
    __tablename__ = "login_events"
    organization_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=True, index=True)
    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    device_fingerprint_hash: Mapped[str | None] = mapped_column(String(128))
    ip_hash: Mapped[str | None] = mapped_column(String(128))
    user_agent: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)


class WabaBranchConfig(IdMixin, TimestampMixin, Base):
    __tablename__ = "waba_branch_configs"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    waba_business_account_id: Mapped[str | None] = mapped_column(String(160))
    phone_number_id: Mapped[str | None] = mapped_column(String(160), unique=True, nullable=True, index=True)
    phone_display_number: Mapped[str | None] = mapped_column(String(80))
    webhook_verify_token_hash: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(80), default="NOT_CONFIGURED", nullable=False, index=True)
    inbound_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    outbound_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    __table_args__ = (Index("ix_waba_branch_configs_org_branch", "organization_id", "branch_id"),)


class LeadRoutingRule(IdMixin, TimestampMixin, Base):
    __tablename__ = "lead_routing_rules"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    strategy: Mapped[str] = mapped_column(String(80), default="ROUND_ROBIN_SEQUENTIAL", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="ACTIVE", nullable=False, index=True)
    max_open_leads_per_agent: Mapped[int | None] = mapped_column(Integer)
    respect_agent_availability: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    __table_args__ = (Index("ix_lead_routing_rules_org_branch", "organization_id", "branch_id"),)


class LeadAssignmentEvent(IdMixin, Base):
    __tablename__ = "lead_assignment_events"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    lead_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("leads.id"), nullable=True, index=True)
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("conversations.id"), nullable=True, index=True)
    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True, index=True)
    previous_agent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    routing_rule_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("lead_routing_rules.id"), nullable=True, index=True)
    assignment_reason: Mapped[str | None] = mapped_column(Text)
    assignment_sequence_number: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    __table_args__ = (
        Index("ix_lead_assignment_events_org_branch", "organization_id", "branch_id"),
        Index("ix_lead_assignment_events_org_branch_agent", "organization_id", "branch_id", "assigned_agent_id"),
    )


class AgentAvailability(IdMixin, Base):
    __tablename__ = "agent_availability"
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), default="AVAILABLE", nullable=False, index=True)
    max_open_leads: Mapped[int | None] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    __table_args__ = (
        Index("ix_agent_availability_org_branch", "organization_id", "branch_id"),
        Index("ix_agent_availability_org_branch_user", "organization_id", "branch_id", "user_id"),
    )


class AreaAlias(BusinessMixin, Base):
    __tablename__ = "area_aliases"
    alias: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    canonical_area: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    confidence: Mapped[str] = mapped_column(String(60), default="MANUAL", nullable=False)


class AreaMomentumSnapshot(BranchScopedMixin, Base):
    __tablename__ = "area_momentum_snapshots"
    area: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    window_label: Mapped[str] = mapped_column(String(80), nullable=False)
    metrics: Mapped[dict] = mapped_column(JSON, nullable=False)
