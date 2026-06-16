from __future__ import annotations

from datetime import datetime
from pathlib import Path
 
 
class XmlGeneratorService:
     """
     Генерация XML GUTDF вынесена в отдельный сервис.
 
     В этом репозитории реализация зависит от доменной модели источника данных.
     Поэтому сейчас сервис создает минимальный XML-заглушку и корректное имя файла.
     """
 
     def build_filename(self, user_id: str, ts: datetime) -> str:
         return f"{user_id}_{ts:%Y%m%d_%H%M%S}.XML"
 
     def generate_stub(self, *, out_dir: Path, user_id: str, ts: datetime) -> Path:
         out_dir.mkdir(parents=True, exist_ok=True)
         filename = self.build_filename(user_id, ts)
         p = out_dir / filename
         p.write_text(
             '<?xml version="1.0" encoding="UTF-8"?>\n'
             "<GUTDF xmlns=\"urn:nbki:gutdf:7.0\">\n"
             "  <header>\n"
             f"    <createdAt>{ts.isoformat()}</createdAt>\n"
             "  </header>\n"
             "  <body/>\n"
             "</GUTDF>\n",
             encoding="utf-8",
         )
         return p
 
