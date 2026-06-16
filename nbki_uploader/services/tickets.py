from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from nbki_uploader.settings import settings
from nbki_uploader.services.subprocess_runner import CmdResult, CommandError, run_checked
 
 
@dataclass(frozen=True)
class TicketFetchResult:
     status_code: int
     body: str
     saved_to: Path | None = None
 
 
class TicketService:
     """
     Получение ticket1/ticket2 через curl.
 
     NBKI URLs в ТЗ описаны как производные от имени исходного файла.
     Реальный URL зависит от соглашений NBKI (demo/prod), поэтому здесь
     используем "base_url + filename".
     """
 
     def build_ticket_filename(self, uploaded_filename: str, ticket_no: int, *, p7m: bool = True) -> str:
         suffix = f"_ticket{ticket_no}.zip.p7m" if p7m else f"_ticket{ticket_no}.zip"
         base = uploaded_filename
         # uploaded_filename usually ends with .zip.p7m (or .enc)
         for ext in [".zip.p7m", ".p7m", ".enc"]:
             if base.endswith(ext):
                 base = base[: -len(ext)]
                 break
         return base + suffix
 
     def fetch_ticket(self, *, ticket_filename: str, out_path: Path) -> TicketFetchResult:
         argv: list[str] = [settings.curl_path, "-sS", "-o", str(out_path), "-w", "%{http_code}"]
 
         if settings.nbki_tls_ca_bundle:
             argv += ["--cacert", settings.nbki_tls_ca_bundle]
         if settings.nbki_tls_cert:
             argv += ["--cert", settings.nbki_tls_cert]
         if settings.nbki_tls_key:
             argv += ["--key", settings.nbki_tls_key]
 
         url = (
             str(settings.nbki_base_url).rstrip("/")
             + "/"
             + settings.nbki_ticket_prefix.strip("/")
             + "/"
             + ticket_filename
         )
         argv += [url]
 
         try:
             res: CmdResult = run_checked(argv)
         except CommandError as e:
             # curl uses non-zero codes for some HTTP/network errors; preserve output for audit
             return TicketFetchResult(status_code=0, body=str(e), saved_to=None)
 
         http_code_str = (res.stdout or "").strip()
         try:
             http_code = int(http_code_str)
         except ValueError:
             http_code = 0
 
         if http_code == 404:
             # Not ready: discard saved file if created
             try:
                 out_path.unlink(missing_ok=True)
             except Exception:  # noqa: BLE001
                 pass
             return TicketFetchResult(status_code=404, body="Not ready", saved_to=None)
 
         if 200 <= http_code < 300:
             return TicketFetchResult(status_code=http_code, body="OK", saved_to=out_path)
 
         # Non-2xx: keep the saved body for troubleshooting
         return TicketFetchResult(status_code=http_code, body="HTTP error", saved_to=out_path if out_path.exists() else None)
 
