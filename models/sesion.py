from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class MensajeSesion:
    rol: str  # "user" | "assistant"
    contenido: str
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "rol": self.rol,
            "contenido": self.contenido,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class Sesion:
    usuario_id: str
    mensajes: list = field(default_factory=list)
    creada_en: datetime = field(default_factory=datetime.utcnow)
    actualizada_en: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "usuario_id": self.usuario_id,
            "mensajes": self.mensajes,
            "creada_en": self.creada_en.isoformat(),
            "actualizada_en": self.actualizada_en.isoformat(),
        }