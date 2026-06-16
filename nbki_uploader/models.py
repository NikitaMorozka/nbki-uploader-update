from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from nbki_uploader.db import Base


class UploadStatus(str, enum.Enum):
    pending = "pending"
    success = "success"
    error = "error"


class TicketStatus(str, enum.Enum):
    pending = "pending"
    ok = "ok"
    error = "error"
    not_ready = "not_ready"


class GutdfFile(Base):
    __tablename__ = "gutdf_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    filename: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    upload_status: Mapped[UploadStatus] = mapped_column(Enum(UploadStatus), default=UploadStatus.pending)
    upload_response: Mapped[str | None] = mapped_column(Text, nullable=True)

    ticket1_status: Mapped[TicketStatus] = mapped_column(Enum(TicketStatus), default=TicketStatus.pending)
    ticket2_status: Mapped[TicketStatus] = mapped_column(Enum(TicketStatus), default=TicketStatus.pending)

    ticket1_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    ticket2_response: Mapped[str | None] = mapped_column(Text, nullable=True)

    ticket1_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    ticket2_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)

    ticket1_last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ticket2_last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Artifact paths (stored under DATA_DIR)
    xml_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    sig_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    zip_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Name of the actually uploaded file (e.g. ...zip.p7m)
    uploaded_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)

    ticket1_xml_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    ticket2_xml_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    ticket1_acceptance_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    ticket2_final_status: Mapped[str | None] = mapped_column(Text, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    gutdf_file_id: Mapped[int | None] = mapped_column(ForeignKey("gutdf_files.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32))

    message: Mapped[str | None] = mapped_column(Text, nullable=True)
 
