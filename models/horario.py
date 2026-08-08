from dataclasses import dataclass


@dataclass
class Horario:
    docente_id: str
    materia_id: str
    dia: str
    hora_inicio: str
    hora_fin: str
    aula: str
    # Referencia al espacio físico en la colección "auditorios".
    # Los horarios creados antes de esta relación solo tienen el texto en "aula".
    auditorio_id: str = ""

    def to_dict(self) -> dict:
        return {
            "docente_id": self.docente_id,
            "materia_id": self.materia_id,
            "dia": self.dia,
            "hora_inicio": self.hora_inicio,
            "hora_fin": self.hora_fin,
            "aula": self.aula,
            "auditorio_id": self.auditorio_id,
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
            auditorio_id=data.get("auditorio_id", ""),
        )
