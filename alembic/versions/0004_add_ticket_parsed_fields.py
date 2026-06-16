"""add ticket parsed fields

Revision ID: 0004_add_ticket_parsed_fields
Revises: 0003_add_artifacts_and_audit
Create Date: 2026-06-16

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_add_ticket_parsed_fields"
down_revision = "0003_add_artifacts_and_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("gutdf_files", sa.Column("ticket1_xml_path", sa.Text(), nullable=True))
    op.add_column("gutdf_files", sa.Column("ticket2_xml_path", sa.Text(), nullable=True))
    op.add_column("gutdf_files", sa.Column("ticket1_acceptance_ok", sa.Boolean(), nullable=True))
    op.add_column("gutdf_files", sa.Column("ticket2_final_status", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("gutdf_files", "ticket2_final_status")
    op.drop_column("gutdf_files", "ticket1_acceptance_ok")
    op.drop_column("gutdf_files", "ticket2_xml_path")
    op.drop_column("gutdf_files", "ticket1_xml_path")

