from dataclasses import dataclass


@dataclass
class Horario:
    docente_id: str
    materia_id: str
    dia: str
    hora_inicio: str
    hora_fin: str
    aula: str

    def to_dict(self) -> dict:
        return {
            "docente_id": self.docente_id,
            "materia_id": self.materia_id,
            "dia": self.dia,
            "hora_inicio": self.hora_inicio,
            "hora_fin": self.hora_fin,
            "aula": self.aula,
        }

    @staticmethod
    def from_dict(data: dict) -> "Horario":
        return Horario(
            docente_id=data.get("docente_id", ""),
            materia_id=data.get("materia_id", ""),
            dia=data.get("dia", ""),
            hora_inicio=data.get("hora_inicio", ""),
            hora_fin=data.get("hora_fin", ""),
            aula=data.get("aula", ""),
        )