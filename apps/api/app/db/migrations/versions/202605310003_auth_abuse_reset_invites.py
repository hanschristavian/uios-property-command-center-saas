"""add auth abuse protection, reset metadata, and user invites

Revision ID: 202605310003
Revises: 202605310002
Create Date: 2026-05-31
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "202605310003"
down_revision = "202605310002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("auth_password_reset_tokens", sa.Column("purpose", sa.String(length=80), server_default="PASSWORD_RESET", nullable=False))
    op.add_column("auth_password_reset_tokens", sa.Column("requested_by", sa.Uuid(), nullable=True))
    op.add_column("auth_password_reset_tokens", sa.Column("ip_hash", sa.String(length=128), nullable=True))
    op.add_column("auth_password_reset_tokens", sa.Column("device_fingerprint_hash", sa.String(length=128), nullable=True))
    op.add_column("auth_password_reset_tokens", sa.Column("status", sa.String(length=40), server_default="ACTIVE", nullable=False))
    op.create_foreign_key("fk_auth_password_reset_tokens_requested_by_users", "auth_password_reset_tokens", "users", ["requested_by"], ["id"])
    op.create_index("ix_auth_password_reset_tokens_purpose", "auth_password_reset_tokens", ["purpose"])
    op.create_index("ix_auth_password_reset_tokens_status", "auth_password_reset_tokens", ["status"])

    op.create_table(
        "auth_rate_limit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("ip_hash", sa.String(length=128), nullable=True),
        sa.Column("device_fingerprint_hash", sa.String(length=128), nullable=True),
        sa.Column("event_type", sa.String(length=80), nullable=False),
        sa.Column("window_key", sa.String(length=160), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("blocked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_auth_rate_limit_events_organization_id", "auth_rate_limit_events", ["organization_id"])
    op.create_index("ix_auth_rate_limit_events_user_id", "auth_rate_limit_events", ["user_id"])
    op.create_index("ix_auth_rate_limit_events_email", "auth_rate_limit_events", ["email"])
    op.create_index("ix_auth_rate_limit_events_ip_hash", "auth_rate_limit_events", ["ip_hash"])
    op.create_index("ix_auth_rate_limit_events_device_fingerprint_hash", "auth_rate_limit_events", ["device_fingerprint_hash"])
    op.create_index("ix_auth_rate_limit_events_event_type", "auth_rate_limit_events", ["event_type"])
    op.create_index("ix_auth_rate_limit_events_window_key", "auth_rate_limit_events", ["window_key"])
    op.create_index("ix_auth_rate_limit_events_blocked_until", "auth_rate_limit_events", ["blocked_until"])
    op.create_index("ix_auth_rate_limit_events_created_at", "auth_rate_limit_events", ["created_at"])
    op.create_index("ix_auth_rate_limit_email_window", "auth_rate_limit_events", ["email", "window_key", "event_type"])
    op.create_index("ix_auth_rate_limit_ip_window", "auth_rate_limit_events", ["ip_hash", "window_key", "event_type"])

    op.create_table(
        "user_invites",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("role_name", sa.String(length=80), nullable=False),
        sa.Column("invited_by", sa.Uuid(), nullable=True),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["invited_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_invites_created_at", "user_invites", ["created_at"])
    op.create_index("ix_user_invites_updated_at", "user_invites", ["updated_at"])
    op.create_index("ix_user_invites_organization_id", "user_invites", ["organization_id"])
    op.create_index("ix_user_invites_branch_id", "user_invites", ["branch_id"])
    op.create_index("ix_user_invites_email", "user_invites", ["email"])
    op.create_index("ix_user_invites_role_name", "user_invites", ["role_name"])
    op.create_index("ix_user_invites_invited_by", "user_invites", ["invited_by"])
    op.create_index("ix_user_invites_token_hash", "user_invites", ["token_hash"])
    op.create_index("ix_user_invites_status", "user_invites", ["status"])
    op.create_index("ix_user_invites_expires_at", "user_invites", ["expires_at"])
    op.create_index("ix_user_invites_org_branch_status", "user_invites", ["organization_id", "branch_id", "status"])
    op.create_index("ix_user_invites_org_email_status", "user_invites", ["organization_id", "email", "status"])


def downgrade() -> None:
    op.drop_index("ix_user_invites_org_email_status", table_name="user_invites")
    op.drop_index("ix_user_invites_org_branch_status", table_name="user_invites")
    op.drop_index("ix_user_invites_expires_at", table_name="user_invites")
    op.drop_index("ix_user_invites_status", table_name="user_invites")
    op.drop_index("ix_user_invites_token_hash", table_name="user_invites")
    op.drop_index("ix_user_invites_invited_by", table_name="user_invites")
    op.drop_index("ix_user_invites_role_name", table_name="user_invites")
    op.drop_index("ix_user_invites_email", table_name="user_invites")
    op.drop_index("ix_user_invites_branch_id", table_name="user_invites")
    op.drop_index("ix_user_invites_organization_id", table_name="user_invites")
    op.drop_index("ix_user_invites_updated_at", table_name="user_invites")
    op.drop_index("ix_user_invites_created_at", table_name="user_invites")
    op.drop_table("user_invites")

    op.drop_index("ix_auth_rate_limit_ip_window", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_email_window", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_created_at", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_blocked_until", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_window_key", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_event_type", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_device_fingerprint_hash", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_ip_hash", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_email", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_user_id", table_name="auth_rate_limit_events")
    op.drop_index("ix_auth_rate_limit_events_organization_id", table_name="auth_rate_limit_events")
    op.drop_table("auth_rate_limit_events")

    op.drop_index("ix_auth_password_reset_tokens_status", table_name="auth_password_reset_tokens")
    op.drop_index("ix_auth_password_reset_tokens_purpose", table_name="auth_password_reset_tokens")
    op.drop_constraint("fk_auth_password_reset_tokens_requested_by_users", "auth_password_reset_tokens", type_="foreignkey")
    op.drop_column("auth_password_reset_tokens", "status")
    op.drop_column("auth_password_reset_tokens", "device_fingerprint_hash")
    op.drop_column("auth_password_reset_tokens", "ip_hash")
    op.drop_column("auth_password_reset_tokens", "requested_by")
    op.drop_column("auth_password_reset_tokens", "purpose")
