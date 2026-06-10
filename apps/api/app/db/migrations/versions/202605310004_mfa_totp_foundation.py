"""add TOTP MFA foundation

Revision ID: 202605310004
Revises: 202605310003
Create Date: 2026-05-31
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "202605310004"
down_revision = "202605310003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("mfa_status", sa.String(length=40), server_default="DISABLED", nullable=False))
    op.add_column("users", sa.Column("mfa_required", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column("users", sa.Column("mfa_totp_secret", sa.String(length=128), nullable=True))
    op.add_column("users", sa.Column("mfa_enabled_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("mfa_last_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_users_mfa_status", "users", ["mfa_status"])

    op.create_table(
        "auth_mfa_recovery_codes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("code_hash", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_auth_mfa_recovery_codes_organization_id", "auth_mfa_recovery_codes", ["organization_id"])
    op.create_index("ix_auth_mfa_recovery_codes_user_id", "auth_mfa_recovery_codes", ["user_id"])
    op.create_index("ix_auth_mfa_recovery_codes_code_hash", "auth_mfa_recovery_codes", ["code_hash"])
    op.create_index("ix_auth_mfa_recovery_codes_status", "auth_mfa_recovery_codes", ["status"])
    op.create_index("ix_auth_mfa_recovery_codes_created_at", "auth_mfa_recovery_codes", ["created_at"])
    op.create_index("ix_auth_mfa_recovery_codes_org_user_status", "auth_mfa_recovery_codes", ["organization_id", "user_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_auth_mfa_recovery_codes_org_user_status", table_name="auth_mfa_recovery_codes")
    op.drop_index("ix_auth_mfa_recovery_codes_created_at", table_name="auth_mfa_recovery_codes")
    op.drop_index("ix_auth_mfa_recovery_codes_status", table_name="auth_mfa_recovery_codes")
    op.drop_index("ix_auth_mfa_recovery_codes_code_hash", table_name="auth_mfa_recovery_codes")
    op.drop_index("ix_auth_mfa_recovery_codes_user_id", table_name="auth_mfa_recovery_codes")
    op.drop_index("ix_auth_mfa_recovery_codes_organization_id", table_name="auth_mfa_recovery_codes")
    op.drop_table("auth_mfa_recovery_codes")

    op.drop_index("ix_users_mfa_status", table_name="users")
    op.drop_column("users", "mfa_last_verified_at")
    op.drop_column("users", "mfa_enabled_at")
    op.drop_column("users", "mfa_totp_secret")
    op.drop_column("users", "mfa_required")
    op.drop_column("users", "mfa_status")
