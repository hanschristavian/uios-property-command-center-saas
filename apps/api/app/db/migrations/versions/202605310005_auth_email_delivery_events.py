"""add auth email delivery events

Revision ID: 202605310005
Revises: 202605310004
Create Date: 2026-05-31
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "202605310005"
down_revision = "202605310004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_email_delivery_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("invite_id", sa.Uuid(), nullable=True),
        sa.Column("token_id", sa.Uuid(), nullable=True),
        sa.Column("recipient_email", sa.String(length=255), nullable=False),
        sa.Column("template_type", sa.String(length=80), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("body_preview", sa.Text(), nullable=True),
        sa.Column("delivery_mode", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=80), nullable=False),
        sa.Column("blocked_reason", sa.Text(), nullable=True),
        sa.Column("provider_message_id", sa.String(length=255), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["invite_id"], ["user_invites.id"]),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["token_id"], ["auth_password_reset_tokens.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_auth_email_delivery_events_organization_id", "auth_email_delivery_events", ["organization_id"])
    op.create_index("ix_auth_email_delivery_events_user_id", "auth_email_delivery_events", ["user_id"])
    op.create_index("ix_auth_email_delivery_events_invite_id", "auth_email_delivery_events", ["invite_id"])
    op.create_index("ix_auth_email_delivery_events_token_id", "auth_email_delivery_events", ["token_id"])
    op.create_index("ix_auth_email_delivery_events_recipient_email", "auth_email_delivery_events", ["recipient_email"])
    op.create_index("ix_auth_email_delivery_events_template_type", "auth_email_delivery_events", ["template_type"])
    op.create_index("ix_auth_email_delivery_events_delivery_mode", "auth_email_delivery_events", ["delivery_mode"])
    op.create_index("ix_auth_email_delivery_events_status", "auth_email_delivery_events", ["status"])
    op.create_index("ix_auth_email_delivery_events_created_at", "auth_email_delivery_events", ["created_at"])
    op.create_index("ix_auth_email_events_org_template_status", "auth_email_delivery_events", ["organization_id", "template_type", "status"])
    op.create_index("ix_auth_email_events_user_template", "auth_email_delivery_events", ["user_id", "template_type"])


def downgrade() -> None:
    op.drop_index("ix_auth_email_events_user_template", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_events_org_template_status", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_created_at", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_status", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_delivery_mode", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_template_type", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_recipient_email", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_token_id", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_invite_id", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_user_id", table_name="auth_email_delivery_events")
    op.drop_index("ix_auth_email_delivery_events_organization_id", table_name="auth_email_delivery_events")
    op.drop_table("auth_email_delivery_events")
