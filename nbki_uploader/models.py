from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String, Text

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

    id = Column(Integer, primary_key=True)

    filename = Column(String(255), unique=True, index=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    upload_status = Column(Enum(UploadStatus), default=UploadStatus.pending)
    upload_response = Column(Text, nullable=True)

    ticket1_status = Column(Enum(TicketStatus), default=TicketStatus.pending)
    ticket2_status = Column(Enum(TicketStatus), default=TicketStatus.pending)

    ticket1_response = Column(Text, nullable=True)
    ticket2_response = Column(Text, nullable=True)

    ticket1_file_path = Column(Text, nullable=True)
    ticket2_file_path = Column(Text, nullable=True)

    ticket1_last_checked_at = Column(DateTime(timezone=True), nullable=True)
    ticket2_last_checked_at = Column(DateTime(timezone=True), nullable=True)

    # Artifact paths (stored under DATA_DIR)
    xml_file_path = Column(Text, nullable=True)
    sig_file_path = Column(Text, nullable=True)
    zip_file_path = Column(Text, nullable=True)
    encrypted_file_path = Column(Text, nullable=True)

    # Name of the actually uploaded file (e.g. ...zip.p7m)
    uploaded_filename = Column(String(255), nullable=True)

    ticket1_xml_path = Column(Text, nullable=True)
    ticket2_xml_path = Column(Text, nullable=True)
    ticket1_acceptance_ok = Column(Boolean, nullable=True)
    ticket2_final_status = Column(Text, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    gutdf_file_id = Column(Integer, ForeignKey("gutdf_files.id"), nullable=True, index=True)
    action = Column(String(64))
    status = Column(String(32))

    message = Column(Text, nullable=True)
 
