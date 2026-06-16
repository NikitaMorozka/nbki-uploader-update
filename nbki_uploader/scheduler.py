from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from nbki_uploader.db import SessionLocal
from nbki_uploader.models import GutdfFile, TicketStatus, UploadStatus
from nbki_uploader.services.audit import AuditService
from nbki_uploader.services.tickets import TicketService
from nbki_uploader.services.ticket_processing import TicketProcessingService
from nbki_uploader.settings import settings

log = logging.getLogger("nbki_uploader.scheduler")
_audit = AuditService()
_proc = TicketProcessingService()


def _db_session() -> Session:
    return SessionLocal()


def poll_ticket1() -> None:
    svc = TicketService()
    with _db_session() as db:
        rows = (
            db.query(GutdfFile)
            .filter(GutdfFile.upload_status == UploadStatus.success)
            .filter(GutdfFile.ticket1_status.in_([TicketStatus.pending, TicketStatus.not_ready]))
            .order_by(GutdfFile.id.asc())
            .limit(20)
            .all()
        )
        for r in rows:
            r.ticket1_last_checked_at = datetime.now(tz=timezone.utc)
            source_name = r.uploaded_filename or r.filename
            ticket_name = svc.build_ticket_filename(source_name, 1, p7m=True)
            out_path = Path(settings.data_dir) / "tickets" / ticket_name
            out_path.parent.mkdir(parents=True, exist_ok=True)
            res = svc.fetch_ticket(ticket_filename=ticket_name, out_path=out_path)

            if res.status_code == 404:
                r.ticket1_status = TicketStatus.not_ready
                r.ticket1_response = res.body
            elif 200 <= res.status_code < 300 and res.saved_to is not None:
                r.ticket1_status = TicketStatus.ok
                r.ticket1_file_path = str(res.saved_to)
                r.ticket1_response = res.body
                # Try to process immediately (decrypt/unzip/parse)
                try:
                    out_dir = Path(settings.data_dir) / "tickets_unpacked" / f"{Path(r.filename).stem}_ticket1"
                    processed = _proc.process_ticket1(ticket_path=Path(r.ticket1_file_path), out_dir=out_dir)
                    r.ticket1_xml_path = str(processed.xml_path) if processed.xml_path else None
                    r.ticket1_acceptance_ok = processed.acceptance_ok
                except Exception as e:  # noqa: BLE001
                    r.ticket1_acceptance_ok = False
                    r.ticket1_response = (r.ticket1_response or "") + f"\nprocess_error: {e}"
            else:
                r.ticket1_status = TicketStatus.error
                r.ticket1_response = f"{res.status_code}: {res.body}"

            db.add(r)
            _audit.write(
                db,
                gutdf_file_id=r.id,
                action="poll_ticket1",
                status=str(r.ticket1_status),
                message=r.ticket1_response,
            )
        db.commit()


def poll_ticket2() -> None:
    svc = TicketService()
    with _db_session() as db:
        rows = (
            db.query(GutdfFile)
            .filter(GutdfFile.ticket1_status == TicketStatus.ok)
            .filter(GutdfFile.ticket2_status.in_([TicketStatus.pending, TicketStatus.not_ready]))
            .order_by(GutdfFile.id.asc())
            .limit(20)
            .all()
        )
        for r in rows:
            r.ticket2_last_checked_at = datetime.now(tz=timezone.utc)
            source_name = r.uploaded_filename or r.filename
            ticket_name = svc.build_ticket_filename(source_name, 2, p7m=True)
            out_path = Path(settings.data_dir) / "tickets" / ticket_name
            out_path.parent.mkdir(parents=True, exist_ok=True)
            res = svc.fetch_ticket(ticket_filename=ticket_name, out_path=out_path)

            if res.status_code == 404:
                r.ticket2_status = TicketStatus.not_ready
                r.ticket2_response = res.body
            elif 200 <= res.status_code < 300 and res.saved_to is not None:
                r.ticket2_status = TicketStatus.ok
                r.ticket2_file_path = str(res.saved_to)
                r.ticket2_response = res.body
                try:
                    out_dir = Path(settings.data_dir) / "tickets_unpacked" / f"{Path(r.filename).stem}_ticket2"
                    processed = _proc.process_ticket2(ticket_path=Path(r.ticket2_file_path), out_dir=out_dir)
                    r.ticket2_xml_path = str(processed.xml_path) if processed.xml_path else None
                    r.ticket2_final_status = processed.final_status
                except Exception as e:  # noqa: BLE001
                    r.ticket2_response = (r.ticket2_response or "") + f"\nprocess_error: {e}"
            else:
                r.ticket2_status = TicketStatus.error
                r.ticket2_response = f"{res.status_code}: {res.body}"

            db.add(r)
            _audit.write(
                db,
                gutdf_file_id=r.id,
                action="poll_ticket2",
                status=str(r.ticket2_status),
                message=r.ticket2_response,
            )
        db.commit()


def create_scheduler() -> BackgroundScheduler:
    sched = BackgroundScheduler(timezone="UTC")
    sched.add_job(poll_ticket1, "interval", seconds=settings.ticket1_poll_seconds, id="ticket1")
    sched.add_job(poll_ticket2, "interval", seconds=settings.ticket2_poll_seconds, id="ticket2")
    return sched

