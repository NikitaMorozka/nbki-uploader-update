from __future__ import annotations

import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path

from lxml import etree

from nbki_uploader.services.cryptopro import CryptoProCsp


@dataclass(frozen=True)
class ProcessedTicket:
    zip_path: Path
    xml_path: Path | None
    acceptance_ok: bool | None = None
    final_status: str | None = None


class TicketProcessingService:
    def __init__(self) -> None:
        self._csp = CryptoProCsp()

    def _ensure_zip(self, ticket_path: Path) -> Path:
        """
        Returns a path to a .zip file (decrypting .p7m if needed).
        """
        if ticket_path.suffix.lower() == ".zip":
            return ticket_path
        if ticket_path.name.lower().endswith(".zip.p7m") or ticket_path.suffix.lower() == ".p7m":
            out_zip = ticket_path.with_suffix("")  # drop .p7m
            if not out_zip.name.lower().endswith(".zip"):
                out_zip = ticket_path.with_suffix(".zip")
            self._csp.decrypt_p7m(p7m_path=ticket_path, out_path=out_zip)
            return out_zip
        raise ValueError(f"Unsupported ticket file: {ticket_path}")

    def _unzip(self, zip_path: Path, out_dir: Path) -> Path:
        if out_dir.exists():
            shutil.rmtree(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(out_dir)
        return out_dir

    def _find_xml(self, dir_path: Path) -> Path | None:
        for p in dir_path.rglob("*.xml"):
            return p
        for p in dir_path.rglob("*.XML"):
            return p
        return None

    def _parse_acceptance_ok(self, xml_path: Path) -> bool:
        doc = etree.parse(str(xml_path))
        # robust search ignoring namespaces
        return bool(doc.xpath("//*[local-name()='acceptanceStatusOK']"))

    def process_ticket1(self, ticket_path: Path, out_dir: Path) -> ProcessedTicket:
        zip_path = self._ensure_zip(ticket_path)
        unpack_dir = self._unzip(zip_path, out_dir)
        xml_path = self._find_xml(unpack_dir)
        acceptance_ok = self._parse_acceptance_ok(xml_path) if xml_path else False
        return ProcessedTicket(zip_path=zip_path, xml_path=xml_path, acceptance_ok=acceptance_ok)

    def process_ticket2(self, ticket_path: Path, out_dir: Path) -> ProcessedTicket:
        zip_path = self._ensure_zip(ticket_path)
        unpack_dir = self._unzip(zip_path, out_dir)
        xml_path = self._find_xml(unpack_dir)
        # For ticket2, структура может отличаться; сохраняем XML и даем поле final_status как текстовую выжимку при необходимости.
        final_status = "downloaded"
        return ProcessedTicket(zip_path=zip_path, xml_path=xml_path, final_status=final_status)

