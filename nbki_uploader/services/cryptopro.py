from __future__ import annotations

from pathlib import Path

from nbki_uploader.settings import settings
from nbki_uploader.services.subprocess_runner import CmdResult, run_checked
 
 
class CryptoProCsp:
     """
     Обертки над консольными утилитами CryptoPro.
 
     Важно: конкретные флаги подписи/шифрования в CryptoPro могут отличаться
     в зависимости от сборки/настроек. Поэтому команды собираются так, чтобы
     их можно было легко подстроить через конфиг, но общий подход остается:
     Python -> subprocess -> CryptoPro.
     """
 
     def sign_detached_cades_t_der(self, *, xml_path: Path, sig_path: Path) -> CmdResult:
         """
         Создает открепленную подпись CAdES-T в DER.
 
         По умолчанию использует `cryptcp`. Если вашей версии нужны другие ключи,
         поправьте сборку argv в этом методе.
         """
         if not settings.sign_cert_thumbprint and not settings.sign_container:
             raise RuntimeError("SIGN_CERT_THUMBPRINT or SIGN_CONTAINER must be set")
 
         argv: list[str] = [str(settings.cryptcp_path)]
 
         # Common defaults for detached signature:
         # -sign/-s: sign
         # -detached: detached signature
         # -der: DER encoding for signature
         # -cades: CAdES (for CAdES-T often needs -t or a dedicated switch)
         argv += ["-sign", "-detached", "-der", "-cades", "-t"]
 
         # Key material selection:
         if settings.sign_container:
             argv += ["-cont", settings.sign_container]
         if settings.sign_cert_thumbprint:
             argv += ["-thumbprint", settings.sign_cert_thumbprint]
 
         argv += ["-in", str(xml_path), "-out", str(sig_path)]
         return run_checked(argv)
 
     def encrypt_zip_for_nbki(self, *, zip_path: Path, out_path: Path) -> CmdResult:
         """
         Шифрование ZIP на сертификат НБКИ (CMS enveloped).
 
         Фактический формат на стороне НБКИ обычно ожидается как *.p7m/*.enc.
         """
         if not settings.nbki_enc_cert_thumbprint:
             raise RuntimeError("NBKI_ENC_CERT_THUMBPRINT must be set")
 
         argv: list[str] = [str(settings.cryptcp_path)]
         argv += ["-encr", "-der", "-thumbprint", settings.nbki_enc_cert_thumbprint]
         argv += ["-in", str(zip_path), "-out", str(out_path)]
         return run_checked(argv)

     def decrypt_p7m(self, *, p7m_path: Path, out_path: Path) -> CmdResult:
         """
         Расшифровка CMS (*.p7m) в исходный файл (например, ticket.zip).
 
         В зависимости от схемы НБКИ квитанции могут быть:
         - просто ZIP (без .p7m)
         - ZIP.P7M (зашифровано на сертификат организации)
         """
         if not settings.ticket_decrypt_thumbprint and not settings.ticket_decrypt_container:
             raise RuntimeError(
                 "TICKET_DECRYPT_THUMBPRINT or TICKET_DECRYPT_CONTAINER must be set for .p7m tickets"
             )
 
         argv: list[str] = [str(settings.cryptcp_path)]
         argv += ["-decr"]
         if settings.ticket_decrypt_container:
             argv += ["-cont", settings.ticket_decrypt_container]
         if settings.ticket_decrypt_thumbprint:
             argv += ["-thumbprint", settings.ticket_decrypt_thumbprint]
         argv += ["-in", str(p7m_path), "-out", str(out_path)]
         return run_checked(argv)
 
