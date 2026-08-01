from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Conversacion:
    usuario_id: str
    titulo: str
    mensajes: list = field(default_factory=list)
    creada_en: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "usuario_id": self.usuario_id,
            "titulo": self.titulo,
            "mensajes": self.mensajes,
            "creada_en": self.creada_en.isoformat(),
        }