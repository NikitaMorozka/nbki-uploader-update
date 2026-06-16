from __future__ import annotations

import zipfile
from pathlib import Path
 
 
class ZipPackageService:
     def build_zip(self, *, xml_path: Path, sig_path: Path, out_zip_path: Path, mchd_zip: Path | None = None) -> Path:
         out_zip_path.parent.mkdir(parents=True, exist_ok=True)
 
         # Enforce archive content exactly as required.
         members: list[tuple[Path, str]] = [(xml_path, xml_path.name), (sig_path, sig_path.name)]
         if mchd_zip is not None:
             members.append((mchd_zip, mchd_zip.name))
 
         with zipfile.ZipFile(out_zip_path, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
             for src, arcname in members:
                 zf.write(src, arcname=arcname)
 
         return out_zip_path
 
