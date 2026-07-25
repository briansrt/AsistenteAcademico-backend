from dataclasses import dataclass
from datetime import datetime


@dataclass
class Memoria:
    usuario_id: str
    contenido: str  # resumen generado por Claude
    creada_en: datetime = None
    actualizada_en: datetime = None

    def to_dict(self) -> dict:
        return {
            "usuario_id": self.usuario_id,
            "contenido": self.contenido,
            "creada_en": (self.creada_en or datetime.utcnow()).isoformat(),
            "actualizada_en": (self.actualizada_en or datetime.utcnow()).isoformat(),
        }