"""add artifact paths and audit logs

Revision ID: 0003_add_artifacts_and_audit
Revises: 0002_add_ticket_paths_and_polling
Create Date: 2026-06-16

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_add_artifacts_and_audit"
down_revision = "0002_add_ticket_paths_and_polling"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("gutdf_files", sa.Column("xml_file_path", sa.Text(), nullable=True))
    op.add_column("gutdf_files", sa.Column("sig_file_path", sa.Text(), nullable=True))
    op.add_column("gutdf_files", sa.Column("zip_file_path", sa.Text(), nullable=True))
    op.add_column("gutdf_files", sa.Column("encrypted_file_path", sa.Text(), nullable=True))
    op.add_column("gutdf_files", sa.Column("uploaded_filename", sa.String(length=255), nullable=True))

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("gutdf_file_id", sa.Integer(), sa.ForeignKey("gutdf_files.id"), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
    )
    op.create_index("ix_audit_logs_gutdf_file_id", "audit_logs", ["gutdf_file_id"])


def downgrade() -> None:
    op.drop_index("ix_audit_logs_gutdf_file_id", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_column("gutdf_files", "uploaded_filename")
    op.drop_column("gutdf_files", "encrypted_file_path")
    op.drop_column("gutdf_files", "zip_file_path")
    op.drop_column("gutdf_files", "sig_file_path")
    op.drop_column("gutdf_files", "xml_file_path")

