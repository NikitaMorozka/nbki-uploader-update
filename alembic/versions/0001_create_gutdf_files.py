 """create gutdf_files
 
 Revision ID: 0001_create_gutdf_files
 Revises: 
 Create Date: 2026-06-16
 
 """
 
 from __future__ import annotations
 
 import sqlalchemy as sa
 from alembic import op
 
 
 # revision identifiers, used by Alembic.
 revision = "0001_create_gutdf_files"
 down_revision = None
 branch_labels = None
 depends_on = None
 
 
 def upgrade() -> None:
     op.create_table(
         "gutdf_files",
         sa.Column("id", sa.Integer(), primary_key=True),
         sa.Column("filename", sa.String(length=255), nullable=False),
         sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
         sa.Column("upload_status", sa.Enum("pending", "success", "error", name="uploadstatus"), nullable=False),
         sa.Column("upload_response", sa.Text(), nullable=True),
         sa.Column("ticket1_status", sa.Enum("pending", "ok", "error", "not_ready", name="ticketstatus"), nullable=False),
         sa.Column("ticket2_status", sa.Enum("pending", "ok", "error", "not_ready", name="ticketstatus"), nullable=False),
         sa.Column("ticket1_response", sa.Text(), nullable=True),
         sa.Column("ticket2_response", sa.Text(), nullable=True),
         sa.UniqueConstraint("filename"),
     )
     op.create_index("ix_gutdf_files_filename", "gutdf_files", ["filename"])
 
 
 def downgrade() -> None:
     op.drop_index("ix_gutdf_files_filename", table_name="gutdf_files")
     op.drop_table("gutdf_files")
     op.execute("DROP TYPE IF EXISTS uploadstatus")
     op.execute("DROP TYPE IF EXISTS ticketstatus")
 
