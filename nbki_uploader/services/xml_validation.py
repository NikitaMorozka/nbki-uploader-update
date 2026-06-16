from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from lxml import etree
 
 
@dataclass(frozen=True)
class XmlValidationResult:
     ok: bool
     error: str | None = None
 
 
class XmlValidationService:
     def validate_xsd(self, xml_path: Path, xsd_path: Path) -> XmlValidationResult:
         try:
             xml_doc = etree.parse(str(xml_path))
         except Exception as e:  # noqa: BLE001
             return XmlValidationResult(ok=False, error=f"XML parse error: {e}")
 
         try:
             xsd_doc = etree.parse(str(xsd_path))
             schema = etree.XMLSchema(xsd_doc)
         except Exception as e:  # noqa: BLE001
             return XmlValidationResult(ok=False, error=f"XSD parse/schema error: {e}")
 
         ok = schema.validate(xml_doc)
         if ok:
             return XmlValidationResult(ok=True)
 
         # Collect first error (lxml keeps a log)
         err = schema.error_log.last_error
         if err is None:
             return XmlValidationResult(ok=False, error="XSD validation failed (no details).")
         return XmlValidationResult(
             ok=False,
             error=f"XSD validation failed: line={err.line} col={err.column} domain={err.domain_name} "
             f"type={err.type_name}: {err.message}",
         )
 
