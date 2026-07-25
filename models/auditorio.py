from dataclasses import dataclass


@dataclass
class Auditorio:
    nombre: str
    capacidad: int
    videobeam: bool
    aire: bool

    def to_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "capacidad": self.capacidad,
            "videobeam": self.videobeam,
            "aire": self.aire,
        }

    @staticmethod
    def from_dict(data: dict) -> "Auditorio":
        return Auditorio(
            nombre=data.get("nombre", ""),
            capacidad=data.get("capacidad", 0),
            videobeam=data.get("videobeam", False),
            aire=data.get("aire", False),
        )