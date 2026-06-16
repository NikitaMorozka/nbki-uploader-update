"""add ticket paths and polling timestamps

Revision ID: 0002_add_ticket_paths_and_polling
Revises: 0001_create_gutdf_files
Create Date: 2026-06-16

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_add_ticket_paths_and_polling"
down_revision = "0001_create_gutdf_files"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("gutdf_files", sa.Column("ticket1_file_path", sa.Text(), nullable=True))
    op.add_column("gutdf_files", sa.Column("ticket2_file_path", sa.Text(), nullable=True))
    op.add_column("gutdf_files", sa.Column("ticket1_last_checked_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("gutdf_files", sa.Column("ticket2_last_checked_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("gutdf_files", "ticket2_last_checked_at")
    op.drop_column("gutdf_files", "ticket1_last_checked_at")
    op.drop_column("gutdf_files", "ticket2_file_path")
    op.drop_column("gutdf_files", "ticket1_file_path")

