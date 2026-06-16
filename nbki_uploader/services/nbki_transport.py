from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from nbki_uploader.settings import settings
from nbki_uploader.services.subprocess_runner import CmdResult, run_checked
 
 
@dataclass(frozen=True)
class UploadOutcome:
     ok: bool
     raw_response: str
 
 
class NbkiTransportService:
     def upload_file(self, *, encrypted_path: Path) -> UploadOutcome:
         """
         Отправка файла в НБКИ через curl (предпочтительно CryptoPro TLS curl).
 
         NBKI может вернуть HTTP 200 и при ошибке, поэтому анализируем тело.
         """
         argv: list[str] = [settings.curl_path]
         argv += ["-sS"]
 
         if settings.nbki_tls_ca_bundle:
             argv += ["--cacert", settings.nbki_tls_ca_bundle]
         if settings.nbki_tls_cert:
             argv += ["--cert", settings.nbki_tls_cert]
         if settings.nbki_tls_key:
             argv += ["--key", settings.nbki_tls_key]
 
         argv += [
             "-F",
             f"file=@{encrypted_path}",
             "-F",
             f"pathnm={settings.nbki_upload_pathnm}",
             str(settings.nbki_upload_url),
         ]
 
         res: CmdResult = run_checked(argv)
         body = (res.stdout or "") + (("\n" + res.stderr) if res.stderr else "")
         ok = "Success" in body
         return UploadOutcome(ok=ok, raw_response=body.strip())
 
