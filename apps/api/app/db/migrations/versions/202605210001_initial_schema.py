"""initial multi-tenant property command center schema

Revision ID: 202605210001
Revises:
Create Date: 2026-05-21
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "202605210001"
down_revision = None
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def id_col() -> sa.Column:
    return sa.Column("id", UUID, primary_key=True)


def timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def business_cols(*, branch: bool = False) -> list[sa.Column]:
    cols = [
        id_col(),
        sa.Column("organization_id", UUID, sa.ForeignKey("organizations.id"), nullable=False),
    ]
    if branch:
        cols.append(sa.Column("branch_id", UUID, sa.ForeignKey("branches.id"), nullable=True))
    cols.extend(timestamps())
    cols.extend(
        [
            sa.Column("created_by", UUID, sa.ForeignKey("users.id"), nullable=True),
            sa.Column("updated_by", UUID, sa.ForeignKey("users.id"), nullable=True),
        ]
    )
    return cols


def create_business_table(name: str, columns: list[sa.Column], *, branch: bool = False) -> None:
    op.create_table(name, *business_cols(branch=branch), *columns)
    op.create_index(f"ix_{name}_organization_id", name, ["organization_id"])
    if branch:
        op.create_index(f"ix_{name}_branch_id", name, ["branch_id"])


def upgrade() -> None:
    op.create_table(
        "organizations",
        id_col(),
        *timestamps(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("status", sa.String(40), nullable=False, server_default="ACTIVE"),
        sa.Column("created_by", UUID, nullable=True),
        sa.Column("updated_by", UUID, nullable=True),
        sa.UniqueConstraint("slug"),
    )

    op.create_table(
        "users",
        id_col(),
        *timestamps(),
        sa.Column("organization_id", UUID, sa.ForeignKey("organizations.id"), nullable=True),
        sa.Column("branch_id", UUID, nullable=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("normalized_phone", sa.String(40), nullable=True),
        sa.Column("role_name", sa.String(80), nullable=False, server_default="AGENT"),
        sa.Column("status", sa.String(40), nullable=False, server_default="ACTIVE"),
        sa.Column("created_by", UUID, nullable=True),
        sa.Column("updated_by", UUID, nullable=True),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_organization_id", "users", ["organization_id"])
    op.create_index("ix_users_branch_id", "users", ["branch_id"])
    op.create_index("ix_users_normalized_phone", "users", ["normalized_phone"])

    create_business_table(
        "branches",
        [
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("city", sa.String(120), nullable=True),
            sa.Column("status", sa.String(40), nullable=False, server_default="ACTIVE"),
        ],
    )

    create_business_table("roles", [sa.Column("name", sa.String(80), nullable=False), sa.Column("description", sa.Text(), nullable=True)])
    create_business_table("permissions", [sa.Column("code", sa.String(120), nullable=False), sa.Column("description", sa.Text(), nullable=True)])
    create_business_table(
        "organization_memberships",
        [
            sa.Column("user_id", UUID, sa.ForeignKey("users.id"), nullable=False),
            sa.Column("role_name", sa.String(80), nullable=False),
            sa.Column("status", sa.String(40), nullable=False, server_default="ACTIVE"),
        ],
    )
    op.create_index("ix_organization_memberships_user_id", "organization_memberships", ["user_id"])
    create_business_table(
        "branch_memberships",
        [
            sa.Column("user_id", UUID, sa.ForeignKey("users.id"), nullable=False),
            sa.Column("role_name", sa.String(80), nullable=False),
            sa.Column("status", sa.String(40), nullable=False, server_default="ACTIVE"),
        ],
        branch=True,
    )
    op.create_index("ix_branch_memberships_user_id", "branch_memberships", ["user_id"])

    create_business_table(
        "contacts",
        [
            sa.Column("display_name", sa.String(255), nullable=False),
            sa.Column("normalized_phone", sa.String(40), nullable=True),
            sa.Column("email", sa.String(255), nullable=True),
            sa.Column("source", sa.String(80), nullable=True),
            sa.Column("do_not_contact", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("notes", sa.Text(), nullable=True),
        ],
        branch=True,
    )
    op.create_index("ix_contacts_normalized_phone", "contacts", ["normalized_phone"])

    create_business_table("lead_sources", [sa.Column("name", sa.String(120), nullable=False), sa.Column("source_type", sa.String(80), nullable=False)])
    create_business_table(
        "leads",
        [
            sa.Column("contact_id", UUID, sa.ForeignKey("contacts.id"), nullable=True),
            sa.Column("owner_id", UUID, sa.ForeignKey("users.id"), nullable=True),
            sa.Column("lead_source_id", UUID, sa.ForeignKey("lead_sources.id"), nullable=True),
            sa.Column("lifecycle_stage", sa.String(60), nullable=False, server_default="NEW"),
            sa.Column("status", sa.String(60), nullable=False, server_default="OPEN"),
            sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("next_action_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
        ],
        branch=True,
    )
    op.create_index("ix_leads_owner_status_stage", "leads", ["owner_id", "status", "lifecycle_stage"])
    op.create_index("ix_leads_next_action_at", "leads", ["next_action_at"])

    create_business_table("lead_events", [sa.Column("lead_id", UUID, sa.ForeignKey("leads.id"), nullable=False), sa.Column("event_type", sa.String(80), nullable=False), sa.Column("payload", postgresql.JSONB(), nullable=True)], branch=True)
    create_business_table("lead_scores", [sa.Column("lead_id", UUID, sa.ForeignKey("leads.id"), nullable=False), sa.Column("score_type", sa.String(80), nullable=False), sa.Column("score", sa.Integer(), nullable=False), sa.Column("explanation", postgresql.JSONB(), nullable=True)], branch=True)

    create_business_table("listing_sources", [sa.Column("name", sa.String(120), nullable=False), sa.Column("source_type", sa.String(80), nullable=False)])
    create_business_table(
        "listings",
        [
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("area", sa.String(160), nullable=False),
            sa.Column("price", sa.BigInteger(), nullable=False),
            sa.Column("property_type", sa.String(80), nullable=False),
            sa.Column("land_size", sa.Integer(), nullable=True),
            sa.Column("building_size", sa.Integer(), nullable=True),
            sa.Column("bedrooms", sa.Integer(), nullable=True),
            sa.Column("bathrooms", sa.Integer(), nullable=True),
            sa.Column("freshness_status", sa.String(60), nullable=False, server_default="FRESH"),
            sa.Column("status", sa.String(60), nullable=False, server_default="ACTIVE"),
            sa.Column("owner_user_id", UUID, sa.ForeignKey("users.id"), nullable=True),
            sa.Column("source_contact_id", UUID, sa.ForeignKey("contacts.id"), nullable=True),
            sa.Column("listing_source_id", UUID, sa.ForeignKey("listing_sources.id"), nullable=True),
        ],
        branch=True,
    )
    op.create_index("ix_listings_area", "listings", ["area"])
    op.create_index("ix_listings_price", "listings", ["price"])
    create_business_table("listing_versions", [sa.Column("listing_id", UUID, sa.ForeignKey("listings.id"), nullable=False), sa.Column("version_payload", postgresql.JSONB(), nullable=False), sa.Column("reason", sa.String(120), nullable=True)], branch=True)
    create_business_table("listing_contacts", [sa.Column("listing_id", UUID, sa.ForeignKey("listings.id"), nullable=False), sa.Column("contact_id", UUID, sa.ForeignKey("contacts.id"), nullable=False), sa.Column("relationship_type", sa.String(80), nullable=False)], branch=True)

    create_business_table(
        "buyer_requests",
        [
            sa.Column("contact_id", UUID, sa.ForeignKey("contacts.id"), nullable=True),
            sa.Column("budget_min", sa.BigInteger(), nullable=True),
            sa.Column("budget_max", sa.BigInteger(), nullable=True),
            sa.Column("preferred_area", sa.String(160), nullable=True),
            sa.Column("property_type", sa.String(80), nullable=True),
            sa.Column("timeline", sa.String(80), nullable=True),
            sa.Column("financing", sa.String(80), nullable=True),
            sa.Column("status", sa.String(60), nullable=False, server_default="OPEN"),
        ],
        branch=True,
    )
    op.create_index("ix_buyer_requests_budget", "buyer_requests", ["budget_min", "budget_max"])
    create_business_table("buyer_request_events", [sa.Column("buyer_request_id", UUID, sa.ForeignKey("buyer_requests.id"), nullable=False), sa.Column("event_type", sa.String(80), nullable=False), sa.Column("payload", postgresql.JSONB(), nullable=True)], branch=True)

    create_business_table("matches", [sa.Column("buyer_request_id", UUID, sa.ForeignKey("buyer_requests.id"), nullable=False), sa.Column("listing_id", UUID, sa.ForeignKey("listings.id"), nullable=False), sa.Column("score", sa.Integer(), nullable=False), sa.Column("confidence", sa.String(60), nullable=False, server_default="medium"), sa.Column("score_breakdown", postgresql.JSONB(), nullable=True), sa.Column("status", sa.String(60), nullable=False, server_default="CANDIDATE")], branch=True)
    create_business_table("match_explanations", [sa.Column("match_id", UUID, sa.ForeignKey("matches.id"), nullable=False), sa.Column("reason_code", sa.String(120), nullable=False), sa.Column("details", postgresql.JSONB(), nullable=True)], branch=True)

    create_business_table("sold_comp_sources", [sa.Column("name", sa.String(120), nullable=False), sa.Column("source_type", sa.String(80), nullable=False)])
    create_business_table("sold_comps", [sa.Column("area", sa.String(160), nullable=False), sa.Column("sold_price", sa.BigInteger(), nullable=False), sa.Column("property_type", sa.String(80), nullable=True), sa.Column("land_size", sa.Integer(), nullable=True), sa.Column("building_size", sa.Integer(), nullable=True), sa.Column("sold_at", sa.DateTime(timezone=True), nullable=True), sa.Column("source_id", UUID, sa.ForeignKey("sold_comp_sources.id"), nullable=True), sa.Column("confidence", sa.String(60), nullable=False, server_default="UNVERIFIED")], branch=True)
    op.create_index("ix_sold_comps_area", "sold_comps", ["area"])
    op.create_index("ix_sold_comps_sold_price", "sold_comps", ["sold_price"])
    create_business_table("value_checks", [sa.Column("listing_id", UUID, sa.ForeignKey("listings.id"), nullable=False), sa.Column("verdict", sa.String(80), nullable=False), sa.Column("confidence", sa.String(60), nullable=False), sa.Column("payload", postgresql.JSONB(), nullable=False)], branch=True)

    create_business_table("conversations", [sa.Column("contact_id", UUID, sa.ForeignKey("contacts.id"), nullable=True), sa.Column("channel", sa.String(40), nullable=False, server_default="WABA"), sa.Column("status", sa.String(60), nullable=False, server_default="OPEN"), sa.Column("latest_message_at", sa.DateTime(timezone=True), nullable=True)], branch=True)
    create_business_table("messages", [sa.Column("conversation_id", UUID, sa.ForeignKey("conversations.id"), nullable=False), sa.Column("direction", sa.String(20), nullable=False), sa.Column("body", sa.Text(), nullable=False), sa.Column("external_message_id", sa.String(160), nullable=True), sa.Column("status", sa.String(60), nullable=False, server_default="RECEIVED")], branch=True)
    op.create_index("ix_messages_conversation_id", "messages", ["conversation_id"])
    create_business_table("message_drafts", [sa.Column("conversation_id", UUID, sa.ForeignKey("conversations.id"), nullable=False), sa.Column("body", sa.Text(), nullable=False), sa.Column("status", sa.String(60), nullable=False, server_default="DRAFT"), sa.Column("approval_id", UUID, nullable=True)], branch=True)

    create_business_table("waba_accounts", [sa.Column("display_name", sa.String(160), nullable=False), sa.Column("phone_number_id", sa.String(120), nullable=False), sa.Column("status", sa.String(60), nullable=False, server_default="DISABLED")])
    create_business_table("waba_events", [sa.Column("waba_account_id", UUID, sa.ForeignKey("waba_accounts.id"), nullable=True), sa.Column("event_type", sa.String(80), nullable=False), sa.Column("payload", postgresql.JSONB(), nullable=False), sa.Column("status", sa.String(60), nullable=False, server_default="RECEIVED")], branch=True)

    create_business_table("tasks", [sa.Column("title", sa.String(255), nullable=False), sa.Column("assigned_user_id", UUID, sa.ForeignKey("users.id"), nullable=True), sa.Column("lead_id", UUID, sa.ForeignKey("leads.id"), nullable=True), sa.Column("due_at", sa.DateTime(timezone=True), nullable=True), sa.Column("task_type", sa.String(80), nullable=False), sa.Column("status", sa.String(60), nullable=False, server_default="OPEN")], branch=True)
    op.create_index("ix_tasks_due_at", "tasks", ["due_at"])
    create_business_table("appointments", [sa.Column("lead_id", UUID, sa.ForeignKey("leads.id"), nullable=True), sa.Column("assigned_user_id", UUID, sa.ForeignKey("users.id"), nullable=True), sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True), sa.Column("status", sa.String(60), nullable=False, server_default="SCHEDULED"), sa.Column("notes", sa.Text(), nullable=True)], branch=True)

    create_business_table("approvals", [sa.Column("entity_type", sa.String(80), nullable=False), sa.Column("entity_id", UUID, nullable=False), sa.Column("status", sa.String(60), nullable=False, server_default="WAITING_APPROVAL"), sa.Column("requested_by", UUID, sa.ForeignKey("users.id"), nullable=True), sa.Column("decided_by", UUID, sa.ForeignKey("users.id"), nullable=True), sa.Column("decision_reason", sa.Text(), nullable=True)], branch=True)
    op.create_index("ix_approvals_status", "approvals", ["status"])
    create_business_table("approval_events", [sa.Column("approval_id", UUID, sa.ForeignKey("approvals.id"), nullable=False), sa.Column("event_type", sa.String(80), nullable=False), sa.Column("payload", postgresql.JSONB(), nullable=True)], branch=True)

    op.create_table("audit_logs", id_col(), *timestamps(), sa.Column("organization_id", UUID, sa.ForeignKey("organizations.id"), nullable=False), sa.Column("actor_id", UUID, sa.ForeignKey("users.id"), nullable=True), sa.Column("action", sa.String(120), nullable=False), sa.Column("entity_type", sa.String(80), nullable=False), sa.Column("entity_id", UUID, nullable=True), sa.Column("before", postgresql.JSONB(), nullable=True), sa.Column("after", postgresql.JSONB(), nullable=True), sa.Column("blocked_reason", sa.String(160), nullable=True))
    op.create_index("ix_audit_logs_organization_id", "audit_logs", ["organization_id"])

    create_business_table("import_jobs", [sa.Column("source_type", sa.String(80), nullable=False), sa.Column("import_type", sa.String(80), nullable=False, server_default="generic"), sa.Column("status", sa.String(60), nullable=False, server_default="PENDING"), sa.Column("summary", postgresql.JSONB(), nullable=True)], branch=True)
    create_business_table("import_files", [sa.Column("import_job_id", UUID, sa.ForeignKey("import_jobs.id"), nullable=False), sa.Column("filename", sa.String(255), nullable=False), sa.Column("content_sha256", sa.String(64), nullable=True), sa.Column("status", sa.String(60), nullable=False, server_default="STAGED")], branch=True)
    create_business_table("import_rows", [sa.Column("import_file_id", UUID, sa.ForeignKey("import_files.id"), nullable=False), sa.Column("row_number", sa.Integer(), nullable=False), sa.Column("raw_payload", postgresql.JSONB(), nullable=False), sa.Column("status", sa.String(60), nullable=False, server_default="STAGED")], branch=True)

    create_business_table("area_aliases", [sa.Column("alias", sa.String(160), nullable=False), sa.Column("canonical_area", sa.String(160), nullable=False), sa.Column("confidence", sa.String(60), nullable=False, server_default="MANUAL")])
    op.create_index("ix_area_aliases_alias", "area_aliases", ["alias"])
    op.create_index("ix_area_aliases_canonical_area", "area_aliases", ["canonical_area"])
    create_business_table("area_momentum_snapshots", [sa.Column("area", sa.String(160), nullable=False), sa.Column("window_label", sa.String(80), nullable=False), sa.Column("metrics", postgresql.JSONB(), nullable=False)], branch=True)


def downgrade() -> None:
    for table in [
        "area_momentum_snapshots",
        "area_aliases",
        "import_rows",
        "import_files",
        "import_jobs",
        "audit_logs",
        "approval_events",
        "approvals",
        "appointments",
        "tasks",
        "waba_events",
        "waba_accounts",
        "message_drafts",
        "messages",
        "conversations",
        "value_checks",
        "sold_comps",
        "sold_comp_sources",
        "match_explanations",
        "matches",
        "buyer_request_events",
        "buyer_requests",
        "listing_contacts",
        "listing_versions",
        "listings",
        "listing_sources",
        "lead_scores",
        "lead_events",
        "leads",
        "lead_sources",
        "contacts",
        "branch_memberships",
        "organization_memberships",
        "permissions",
        "roles",
        "branches",
        "users",
        "organizations",
    ]:
        op.drop_table(table)
