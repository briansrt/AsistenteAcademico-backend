from dataclasses import dataclass


@dataclass
class Materia:
    nombre: str
    codigo: str
    programa: str

    def to_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "codigo": self.codigo,
            "programa": self.programa,
        }

    @staticmethod
    def from_dict(data: dict) -> "Materia":
        return Materia(
            nombre=data.get("nombre", ""),
            codigo=data.get("codigo", ""),
            programa=data.get("programa", ""),
        )