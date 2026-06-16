from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi import UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text

from nbki_uploader.db import get_db
from nbki_uploader.models import GutdfFile, UploadStatus
from nbki_uploader.services.audit import AuditService
from nbki_uploader.services.nbki_transport import NbkiTransportService
from nbki_uploader.services.xml_generator import XmlGeneratorService
from nbki_uploader.settings import settings
from nbki_uploader.scheduler import create_scheduler
from nbki_uploader.logging_conf import configure_logging
from nbki_uploader.services.cryptopro import CryptoProCsp
from nbki_uploader.services.xml_validation import XmlValidationService
from nbki_uploader.services.zip_package import ZipPackageService
from nbki_uploader.services.ticket_processing import TicketProcessingService

log = logging.getLogger("nbki_uploader")

app = FastAPI(title="NBKI uploader (GUTDF 7.0)")
_scheduler = create_scheduler()
_audit = AuditService()
_ticket_proc = TicketProcessingService()

app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")


@app.on_event("startup")
def _startup() -> None:
    configure_logging()
    Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
    _scheduler.start()
    log.info("Started. data_dir=%s", settings.data_dir)


@app.on_event("shutdown")
def _shutdown() -> None:
    try:
        _scheduler.shutdown(wait=False)
    except Exception:  # noqa: BLE001
        pass


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(Path(__file__).parent / "static" / "index.html"))


class CreateStubRequest(BaseModel):
    user_id: str


class CreateStubResponse(BaseModel):
    filename: str
    xml_path: str


@app.post("/files/stub", response_model=CreateStubResponse)
def create_stub(req: CreateStubRequest, db: Session = Depends(get_db)) -> CreateStubResponse:
    ts = datetime.now(tz=timezone.utc)
    gen = XmlGeneratorService()
    xml_path = gen.generate_stub(out_dir=Path(settings.data_dir) / "xml", user_id=req.user_id, ts=ts)

    row = GutdfFile(filename=xml_path.name)
    db.add(row)
    db.commit()

    return CreateStubResponse(filename=xml_path.name, xml_path=str(xml_path))


class UploadXmlResponse(BaseModel):
    filename: str
    xml_path: str


@app.post("/files/upload-xml", response_model=UploadXmlResponse)
async def upload_xml(file: UploadFile, db: Session = Depends(get_db)) -> UploadXmlResponse:
    if file.filename is None or not file.filename.lower().endswith(".xml"):
        raise HTTPException(status_code=400, detail="Only .xml files are allowed")

    out_dir = Path(settings.data_dir) / "xml"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / Path(file.filename).name

    content = await file.read()
    out_path.write_bytes(content)

    row = GutdfFile(filename=out_path.name)
    row.xml_file_path = str(out_path)
    db.add(row)
    db.commit()

    _audit.write(db, gutdf_file_id=row.id, action="upload_xml", status="ok", message=str(out_path))
    return UploadXmlResponse(filename=out_path.name, xml_path=str(out_path))


class BuildPackageRequest(BaseModel):
    filename: str
    mchd_zip_path: str | None = None


class BuildPackageResponse(BaseModel):
    sig_path: str
    zip_path: str


@app.post("/pipeline/build-package", response_model=BuildPackageResponse)
def build_package(req: BuildPackageRequest, db: Session = Depends(get_db)) -> BuildPackageResponse:
    row = db.query(GutdfFile).filter(GutdfFile.filename == req.filename).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="File not found in DB")

    xml_path = Path(row.xml_file_path or (Path(settings.data_dir) / "xml" / row.filename))
    work_dir = Path(settings.data_dir) / "work" / Path(row.filename).stem
    work_dir.mkdir(parents=True, exist_ok=True)

    sig_path = work_dir / (xml_path.name + ".sig")
    zip_path = work_dir / (Path(row.filename).stem + ".zip")

    csp = CryptoProCsp()
    zipper = ZipPackageService()
    validator = XmlValidationService()

    try:
        if settings.br_xsd_path is None:
            raise RuntimeError("BR_XSD_PATH must be set to validate XML before signing")
        v = validator.validate_xsd(xml_path=xml_path, xsd_path=Path(settings.br_xsd_path))
        if not v.ok:
            raise RuntimeError(v.error or "XSD validation failed")

        csp.sign_detached_cades_t_der(xml_path=xml_path, sig_path=sig_path)
        mchd = Path(req.mchd_zip_path) if req.mchd_zip_path else None
        zipper.build_zip(xml_path=xml_path, sig_path=sig_path, out_zip_path=zip_path, mchd_zip=mchd)
    except Exception as e:  # noqa: BLE001
        _audit.write(db, gutdf_file_id=row.id, action="build_package", status="error", message=str(e))
        raise

    row.sig_file_path = str(sig_path)
    row.zip_file_path = str(zip_path)
    db.add(row)
    db.commit()
    _audit.write(db, gutdf_file_id=row.id, action="build_package", status="ok", message=str(zip_path))

    return BuildPackageResponse(sig_path=str(sig_path), zip_path=str(zip_path))


class EncryptRequest(BaseModel):
    filename: str


class EncryptResponse(BaseModel):
    encrypted_path: str


@app.post("/pipeline/encrypt", response_model=EncryptResponse)
def encrypt(req: EncryptRequest, db: Session = Depends(get_db)) -> EncryptResponse:
    row = db.query(GutdfFile).filter(GutdfFile.filename == req.filename).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="File not found in DB")
    if not row.zip_file_path:
        raise HTTPException(status_code=400, detail="zip_file_path is empty; build package first")

    zip_path = Path(row.zip_file_path)
    out_path = zip_path.with_suffix(zip_path.suffix + ".p7m")

    csp = CryptoProCsp()
    try:
        csp.encrypt_zip_for_nbki(zip_path=zip_path, out_path=out_path)
    except Exception as e:  # noqa: BLE001
        _audit.write(db, gutdf_file_id=row.id, action="encrypt", status="error", message=str(e))
        raise

    row.encrypted_file_path = str(out_path)
    row.uploaded_filename = out_path.name
    db.add(row)
    db.commit()
    _audit.write(db, gutdf_file_id=row.id, action="encrypt", status="ok", message=str(out_path))

    return EncryptResponse(encrypted_path=str(out_path))


class ProcessTicketRequest(BaseModel):
    filename: str
    ticket_no: int


class ProcessTicketResponse(BaseModel):
    xml_path: str | None
    acceptance_ok: bool | None = None
    final_status: str | None = None


class FetchTicketRequest(BaseModel):
    filename: str
    ticket_no: int


@app.post("/tickets/fetch")
def fetch_ticket(req: FetchTicketRequest, db: Session = Depends(get_db)) -> dict:
    if req.ticket_no not in (1, 2):
        raise HTTPException(status_code=400, detail="ticket_no must be 1 or 2")
    row = db.query(GutdfFile).filter(GutdfFile.filename == req.filename).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="File not found in DB")
    source_name = row.uploaded_filename or row.filename
    from nbki_uploader.services.tickets import TicketService

    svc = TicketService()
    ticket_name = svc.build_ticket_filename(source_name, req.ticket_no, p7m=True)
    out_path = Path(settings.data_dir) / "tickets" / ticket_name
    out_path.parent.mkdir(parents=True, exist_ok=True)
    res = svc.fetch_ticket(ticket_filename=ticket_name, out_path=out_path)
    if req.ticket_no == 1:
        row.ticket1_file_path = str(res.saved_to) if res.saved_to else row.ticket1_file_path
        row.ticket1_response = res.body
    else:
        row.ticket2_file_path = str(res.saved_to) if res.saved_to else row.ticket2_file_path
        row.ticket2_response = res.body
    db.add(row)
    db.commit()
    _audit.write(db, gutdf_file_id=row.id, action=f"fetch_ticket{req.ticket_no}", status=str(res.status_code), message=res.body)
    return {"status_code": res.status_code, "saved_to": str(res.saved_to) if res.saved_to else None, "body": res.body}


@app.post("/tickets/process", response_model=ProcessTicketResponse)
def process_ticket(req: ProcessTicketRequest, db: Session = Depends(get_db)) -> ProcessTicketResponse:
    if req.ticket_no not in (1, 2):
        raise HTTPException(status_code=400, detail="ticket_no must be 1 or 2")

    row = db.query(GutdfFile).filter(GutdfFile.filename == req.filename).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="File not found in DB")

    ticket_path_str = row.ticket1_file_path if req.ticket_no == 1 else row.ticket2_file_path
    if not ticket_path_str:
        raise HTTPException(status_code=400, detail="ticket file path is empty; wait for download or fetch manually")

    ticket_path = Path(ticket_path_str)
    out_dir = Path(settings.data_dir) / "tickets_unpacked" / f"{Path(req.filename).stem}_ticket{req.ticket_no}"
    try:
        if req.ticket_no == 1:
            processed = _ticket_proc.process_ticket1(ticket_path=ticket_path, out_dir=out_dir)
            row.ticket1_xml_path = str(processed.xml_path) if processed.xml_path else None
            row.ticket1_acceptance_ok = processed.acceptance_ok
            db.add(row)
            db.commit()
            _audit.write(
                db,
                gutdf_file_id=row.id,
                action="process_ticket1",
                status="ok" if processed.acceptance_ok else "error",
                message=str(processed.xml_path) if processed.xml_path else "no xml",
            )
            return ProcessTicketResponse(
                xml_path=str(processed.xml_path) if processed.xml_path else None,
                acceptance_ok=processed.acceptance_ok,
            )

        processed = _ticket_proc.process_ticket2(ticket_path=ticket_path, out_dir=out_dir)
        row.ticket2_xml_path = str(processed.xml_path) if processed.xml_path else None
        row.ticket2_final_status = processed.final_status
        db.add(row)
        db.commit()
        _audit.write(
            db,
            gutdf_file_id=row.id,
            action="process_ticket2",
            status="ok",
            message=str(processed.xml_path) if processed.xml_path else "no xml",
        )
        return ProcessTicketResponse(
            xml_path=str(processed.xml_path) if processed.xml_path else None,
            final_status=processed.final_status,
        )
    except Exception as e:  # noqa: BLE001
        _audit.write(db, gutdf_file_id=row.id, action=f"process_ticket{req.ticket_no}", status="error", message=str(e))
        raise


class UploadRequest(BaseModel):
    filename: str
    encrypted_path: str


class UploadResponse(BaseModel):
    ok: bool
    response: str


@app.post("/nbki/upload", response_model=UploadResponse)
def upload(req: UploadRequest, db: Session = Depends(get_db)) -> UploadResponse:
    row = db.query(GutdfFile).filter(GutdfFile.filename == req.filename).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="File not found in DB")

    svc = NbkiTransportService()
    outcome = svc.upload_file(encrypted_path=Path(req.encrypted_path))

    row.upload_status = UploadStatus.success if outcome.ok else UploadStatus.error
    row.upload_response = outcome.raw_response
    db.add(row)
    db.commit()
    _audit.write(db, gutdf_file_id=row.id, action="upload", status="ok" if outcome.ok else "error", message=outcome.raw_response)

    return UploadResponse(ok=outcome.ok, response=outcome.raw_response)


class FileRow(BaseModel):
    id: int
    filename: str
    created_at: datetime
    upload_status: UploadStatus
    upload_response: str | None


@app.get("/files", response_model=list[FileRow])
def list_files(db: Session = Depends(get_db)) -> list[FileRow]:
    rows = db.query(GutdfFile).order_by(GutdfFile.id.desc()).limit(200).all()
    return [
        FileRow(
            id=r.id,
            filename=r.filename,
            created_at=r.created_at,
            upload_status=r.upload_status,
            upload_response=r.upload_response,
        )
        for r in rows
    ]
 
