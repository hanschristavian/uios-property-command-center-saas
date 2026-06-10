"""add production auth and RBAC session fields

Revision ID: 202605310002
Revises: 202605310001
Create Date: 2026-05-31
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "202605310002"
down_revision = "202605310001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("password_set_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("failed_login_count", sa.Integer(), server_default="0", nullable=False))
    op.add_column("users", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("auth_status", sa.String(length=40), server_default="ACTIVE", nullable=False))
    op.create_index("ix_users_auth_status", "users", ["auth_status"])

    op.add_column("user_sessions", sa.Column("csrf_token_hash", sa.String(length=128), nullable=True))
    op.add_column("user_sessions", sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("user_sessions", sa.Column("auth_method", sa.String(length=80), server_default="DEV_HEADER", nullable=False))
    op.add_column("user_sessions", sa.Column("session_version", sa.Integer(), server_default="1", nullable=False))
    op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])
    op.create_index("ix_user_sessions_auth_method", "user_sessions", ["auth_method"])

    op.create_table(
        "auth_password_reset_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_auth_password_reset_tokens_organization_id", "auth_password_reset_tokens", ["organization_id"])
    op.create_index("ix_auth_password_reset_tokens_user_id", "auth_password_reset_tokens", ["user_id"])
    op.create_index("ix_auth_password_reset_tokens_token_hash", "auth_password_reset_tokens", ["token_hash"])
    op.create_index("ix_auth_password_reset_tokens_expires_at", "auth_password_reset_tokens", ["expires_at"])
    op.create_index("ix_auth_password_reset_tokens_created_at", "auth_password_reset_tokens", ["created_at"])
    op.create_index("ix_auth_password_reset_tokens_org_user", "auth_password_reset_tokens", ["organization_id", "user_id"])


def downgrade() -> None:
    op.drop_index("ix_auth_password_reset_tokens_org_user", table_name="auth_password_reset_tokens")
    op.drop_index("ix_auth_password_reset_tokens_created_at", table_name="auth_password_reset_tokens")
    op.drop_index("ix_auth_password_reset_tokens_expires_at", table_name="auth_password_reset_tokens")
    op.drop_index("ix_auth_password_reset_tokens_token_hash", table_name="auth_password_reset_tokens")
    op.drop_index("ix_auth_password_reset_tokens_user_id", table_name="auth_password_reset_tokens")
    op.drop_index("ix_auth_password_reset_tokens_organization_id", table_name="auth_password_reset_tokens")
    op.drop_table("auth_password_reset_tokens")

    op.drop_index("ix_user_sessions_auth_method", table_name="user_sessions")
    op.drop_index("ix_user_sessions_expires_at", table_name="user_sessions")
    op.drop_column("user_sessions", "session_version")
    op.drop_column("user_sessions", "auth_method")
    op.drop_column("user_sessions", "expires_at")
    op.drop_column("user_sessions", "csrf_token_hash")

    op.drop_index("ix_users_auth_status", table_name="users")
    op.drop_column("users", "auth_status")
    op.drop_column("users", "locked_until")
    op.drop_column("users", "failed_login_count")
    op.drop_column("users", "last_login_at")
    op.drop_column("users", "password_set_at")
    op.drop_column("users", "password_hash")
