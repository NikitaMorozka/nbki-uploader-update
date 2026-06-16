from __future__ import annotations

from sqlalchemy.orm import Session

from nbki_uploader.models import AuditLog


class AuditService:
    def write(self, db: Session, *, gutdf_file_id: int | None, action: str, status: str, message: str | None) -> None:
        row = AuditLog(gutdf_file_id=gutdf_file_id, action=action, status=status, message=message)
        db.add(row)
        db.commit()

