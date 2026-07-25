from dataclasses import dataclass


@dataclass
class Docente:
    nombre: str
    correo: str
    departamento: str

    def to_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "correo": self.correo,
            "departamento": self.departamento,
        }

    @staticmethod
    def from_dict(data: dict) -> "Docente":
        return Docente(
            nombre=data.get("nombre", ""),
            correo=data.get("correo", ""),
            departamento=data.get("departamento", ""),
        )