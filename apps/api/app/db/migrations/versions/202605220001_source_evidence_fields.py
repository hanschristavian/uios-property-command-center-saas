"""add source evidence and request type fields

Revision ID: 202605220001
Revises: 202605210001
Create Date: 2026-05-22
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "202605220001"
down_revision = "202605210001"
branch_labels = None
depends_on = None


def _add_source_evidence_columns(table: str, *, raw_column: str = "raw_post_text", request_type: bool = False) -> None:
    op.add_column(table, sa.Column("source_message_key", sa.String(length=200), nullable=True))
    op.add_column(table, sa.Column("source_chat", sa.String(length=255), nullable=True))
    op.add_column(table, sa.Column("source_sender", sa.String(length=255), nullable=True))
    op.add_column(table, sa.Column("source_timestamp", sa.DateTime(timezone=True), nullable=True))
    op.add_column(table, sa.Column(raw_column, sa.Text(), nullable=True))
    op.add_column(table, sa.Column("import_batch_id", sa.String(length=120), nullable=True))
    if request_type:
        op.add_column(table, sa.Column("request_type", sa.String(length=20), server_default="UNKNOWN", nullable=False))
    op.add_column(table, sa.Column("source_hash", sa.String(length=64), nullable=True))
    op.add_column(table, sa.Column("source_confidence", sa.String(length=60), nullable=True))


def upgrade() -> None:
    op.add_column("contacts", sa.Column("source_message_key", sa.String(length=200), nullable=True))
    op.add_column("contacts", sa.Column("source_chat", sa.String(length=255), nullable=True))
    op.add_column("contacts", sa.Column("raw_inbound_text", sa.Text(), nullable=True))
    op.add_column("contacts", sa.Column("source_hash", sa.String(length=64), nullable=True))
    op.add_column("contacts", sa.Column("import_batch_id", sa.String(length=120), nullable=True))
    op.add_column("contacts", sa.Column("source_confidence", sa.String(length=60), nullable=True))
    op.create_index("ix_contacts_source_message_key", "contacts", ["source_message_key"])
    op.create_index("ix_contacts_import_batch_id", "contacts", ["import_batch_id"])
    op.create_index("ix_contacts_org_source_message_key", "contacts", ["organization_id", "source_message_key"])
    op.create_index("ix_contacts_org_import_batch_id", "contacts", ["organization_id", "import_batch_id"])

    op.add_column("leads", sa.Column("source_message_key", sa.String(length=200), nullable=True))
    op.add_column("leads", sa.Column("source_chat", sa.String(length=255), nullable=True))
    op.add_column("leads", sa.Column("raw_inbound_text", sa.Text(), nullable=True))
    op.add_column("leads", sa.Column("source_hash", sa.String(length=64), nullable=True))
    op.add_column("leads", sa.Column("import_batch_id", sa.String(length=120), nullable=True))
    op.add_column("leads", sa.Column("source_confidence", sa.String(length=60), nullable=True))
    op.create_index("ix_leads_source_message_key", "leads", ["source_message_key"])
    op.create_index("ix_leads_import_batch_id", "leads", ["import_batch_id"])
    op.create_index("ix_leads_org_source_message_key", "leads", ["organization_id", "source_message_key"])
    op.create_index("ix_leads_org_import_batch_id", "leads", ["organization_id", "import_batch_id"])

    _add_source_evidence_columns("listings")
    op.add_column("listings", sa.Column("repost_group_key", sa.String(length=200), nullable=True))
    op.add_column("listings", sa.Column("duplicate_group_key", sa.String(length=200), nullable=True))
    op.add_column("listings", sa.Column("sold_suppression_key", sa.String(length=200), nullable=True))
    for name in ("source_message_key", "import_batch_id", "repost_group_key", "duplicate_group_key", "sold_suppression_key"):
        op.create_index(f"ix_listings_{name}", "listings", [name])
    op.create_index("ix_listings_org_source_message_key", "listings", ["organization_id", "source_message_key"])
    op.create_index("ix_listings_org_import_batch_id", "listings", ["organization_id", "import_batch_id"])
    op.create_index("ix_listings_org_repost_group_key", "listings", ["organization_id", "repost_group_key"])
    op.create_index("ix_listings_org_duplicate_group_key", "listings", ["organization_id", "duplicate_group_key"])
    op.create_index("ix_listings_org_sold_suppression_key", "listings", ["organization_id", "sold_suppression_key"])

    _add_source_evidence_columns("buyer_requests", request_type=True)
    op.add_column("buyer_requests", sa.Column("duplicate_group_key", sa.String(length=200), nullable=True))
    for name in ("source_message_key", "import_batch_id", "duplicate_group_key"):
        op.create_index(f"ix_buyer_requests_{name}", "buyer_requests", [name])
    op.create_index("ix_buyer_requests_org_source_message_key", "buyer_requests", ["organization_id", "source_message_key"])
    op.create_index("ix_buyer_requests_org_import_batch_id", "buyer_requests", ["organization_id", "import_batch_id"])
    op.create_index("ix_buyer_requests_org_duplicate_group_key", "buyer_requests", ["organization_id", "duplicate_group_key"])

    _add_source_evidence_columns("sold_comps")
    op.add_column("sold_comps", sa.Column("sold_comp_fingerprint", sa.String(length=200), nullable=True))
    op.add_column("sold_comps", sa.Column("source_listing_id", sa.String(length=120), nullable=True))
    op.add_column("sold_comps", sa.Column("source_listing_message_key", sa.String(length=200), nullable=True))
    op.add_column("sold_comps", sa.Column("evidence_type", sa.String(length=120), nullable=True))
    op.add_column("sold_comps", sa.Column("valuation_disclaimer_ack", sa.Boolean(), server_default=sa.false(), nullable=False))
    for name in ("source_message_key", "import_batch_id", "sold_comp_fingerprint"):
        op.create_index(f"ix_sold_comps_{name}", "sold_comps", [name])
    op.create_index("ix_sold_comps_org_source_message_key", "sold_comps", ["organization_id", "source_message_key"])
    op.create_index("ix_sold_comps_org_import_batch_id", "sold_comps", ["organization_id", "import_batch_id"])
    op.create_index("ix_sold_comps_org_fingerprint", "sold_comps", ["organization_id", "sold_comp_fingerprint"])
    op.create_index("ix_sold_comps_org_source_listing_message_key", "sold_comps", ["organization_id", "source_listing_message_key"])

    op.add_column("import_jobs", sa.Column("source_hash", sa.String(length=64), nullable=True))
    op.add_column("import_jobs", sa.Column("import_batch_id", sa.String(length=120), nullable=True))
    op.create_index("ix_import_jobs_import_batch_id", "import_jobs", ["import_batch_id"])
    op.create_index("ix_import_jobs_org_import_batch_id", "import_jobs", ["organization_id", "import_batch_id"])

    op.add_column("import_files", sa.Column("source_hash", sa.String(length=64), nullable=True))

    op.add_column("import_rows", sa.Column("source_hash", sa.String(length=64), nullable=True))
    op.add_column("import_rows", sa.Column("raw_text", sa.Text(), nullable=True))
    op.add_column("import_rows", sa.Column("source_message_key", sa.String(length=200), nullable=True))
    op.add_column("import_rows", sa.Column("row_classification", sa.String(length=60), nullable=True))
    op.add_column("import_rows", sa.Column("parse_confidence", sa.String(length=60), nullable=True))
    op.add_column("import_rows", sa.Column("warnings", sa.JSON(), nullable=True))
    op.add_column("import_rows", sa.Column("rejected_reason", sa.Text(), nullable=True))
    op.add_column("import_rows", sa.Column("committed_entity_type", sa.String(length=80), nullable=True))
    op.add_column("import_rows", sa.Column("committed_entity_id", sa.String(length=120), nullable=True))
    op.create_index("ix_import_rows_source_message_key", "import_rows", ["source_message_key"])
    op.create_index("ix_import_rows_org_source_message_key", "import_rows", ["organization_id", "source_message_key"])


def downgrade() -> None:
    for name in ("ix_import_rows_org_source_message_key", "ix_import_rows_source_message_key"):
        op.drop_index(name, table_name="import_rows")
    for column in ("committed_entity_id", "committed_entity_type", "rejected_reason", "warnings", "parse_confidence", "row_classification", "source_message_key", "raw_text", "source_hash"):
        op.drop_column("import_rows", column)

    op.drop_column("import_files", "source_hash")

    for name in ("ix_import_jobs_org_import_batch_id", "ix_import_jobs_import_batch_id"):
        op.drop_index(name, table_name="import_jobs")
    for column in ("import_batch_id", "source_hash"):
        op.drop_column("import_jobs", column)

    for name in ("ix_sold_comps_org_source_listing_message_key", "ix_sold_comps_org_fingerprint", "ix_sold_comps_org_import_batch_id", "ix_sold_comps_org_source_message_key", "ix_sold_comps_sold_comp_fingerprint", "ix_sold_comps_import_batch_id", "ix_sold_comps_source_message_key"):
        op.drop_index(name, table_name="sold_comps")
    for column in ("valuation_disclaimer_ack", "evidence_type", "source_listing_message_key", "source_listing_id", "sold_comp_fingerprint", "source_confidence", "source_hash", "import_batch_id", "raw_post_text", "source_timestamp", "source_sender", "source_chat", "source_message_key"):
        op.drop_column("sold_comps", column)

    for name in ("ix_buyer_requests_org_duplicate_group_key", "ix_buyer_requests_org_import_batch_id", "ix_buyer_requests_org_source_message_key", "ix_buyer_requests_duplicate_group_key", "ix_buyer_requests_import_batch_id", "ix_buyer_requests_source_message_key"):
        op.drop_index(name, table_name="buyer_requests")
    for column in ("duplicate_group_key", "source_confidence", "source_hash", "request_type", "import_batch_id", "raw_post_text", "source_timestamp", "source_sender", "source_chat", "source_message_key"):
        op.drop_column("buyer_requests", column)

    for name in ("ix_listings_org_sold_suppression_key", "ix_listings_org_duplicate_group_key", "ix_listings_org_repost_group_key", "ix_listings_org_import_batch_id", "ix_listings_org_source_message_key", "ix_listings_sold_suppression_key", "ix_listings_duplicate_group_key", "ix_listings_repost_group_key", "ix_listings_import_batch_id", "ix_listings_source_message_key"):
        op.drop_index(name, table_name="listings")
    for column in ("sold_suppression_key", "duplicate_group_key", "repost_group_key", "source_confidence", "source_hash", "import_batch_id", "raw_post_text", "source_timestamp", "source_sender", "source_chat", "source_message_key"):
        op.drop_column("listings", column)

    for name in ("ix_leads_org_import_batch_id", "ix_leads_org_source_message_key", "ix_leads_import_batch_id", "ix_leads_source_message_key"):
        op.drop_index(name, table_name="leads")
    for column in ("source_confidence", "import_batch_id", "source_hash", "raw_inbound_text", "source_chat", "source_message_key"):
        op.drop_column("leads", column)

    for name in ("ix_contacts_org_import_batch_id", "ix_contacts_org_source_message_key", "ix_contacts_import_batch_id", "ix_contacts_source_message_key"):
        op.drop_index(name, table_name="contacts")
    for column in ("source_confidence", "import_batch_id", "source_hash", "raw_inbound_text", "source_chat", "source_message_key"):
        op.drop_column("contacts", column)
