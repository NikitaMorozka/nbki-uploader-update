from __future__ import annotations

from pathlib import Path

from pydantic import AnyUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://nbki:nbki@localhost:5432/nbki"

    nbki_upload_url: AnyUrl = "https://reports.demo.nbki.ru/inout/cgi-bin/uploadvb.cgi"
    nbki_base_url: AnyUrl = "https://reports.demo.nbki.ru/inout/cgi-bin/"
    nbki_upload_pathnm: str = "uploadGUTDF"
    nbki_ticket_prefix: str = "outGUTDF"

    cprocsp_bin_dir: Path = Path("/opt/cprocsp/bin/amd64")
    cryptcp_path: Path = Path("/opt/cprocsp/bin/amd64/cryptcp")
    certmgr_path: Path = Path("/opt/cprocsp/bin/amd64/certmgr")
    csptest_path: Path = Path("/opt/cprocsp/bin/amd64/csptest")

    curl_path: str = "curl"
    nbki_tls_cert: str | None = None
    nbki_tls_key: str | None = None
    nbki_tls_ca_bundle: str | None = None

    sign_cert_thumbprint: str | None = None
    sign_container: str | None = None
    nbki_enc_cert_thumbprint: str | None = None

    # XSD validation
    br_xsd_path: Path | None = None

    # Ticket processing (decrypt .p7m to .zip if needed)
    ticket_decrypt_thumbprint: str | None = None
    ticket_decrypt_container: str | None = None

    ticket1_poll_seconds: int = 60
    ticket2_poll_seconds: int = 300

    data_dir: Path = Path("./data")

    log_level: str = "INFO"
 
 
settings = Settings()
 
