import logging
from bson import ObjectId
from bson.errors import InvalidId
from database.connection import get_db
from services import mongo_service

logger = logging.getLogger(__name__)


def _col():
    return get_db()["horarios"]


def _populate(horario: dict) -> dict:
    """Agrega los datos completos de docente y materia al horario."""
    if not horario:
        return horario

    db = get_db()

    docente_id = horario.get("docente_id")
    if docente_id:
        try:
            docente = db["docentes"].find_one({"_id": ObjectId(docente_id)})
            if docente:
                docente["_id"] = str(docente["_id"])
                horario["docente"] = docente
        except (InvalidId, Exception) as e:
            logger.warning("No se pudo poblar docente %s: %s", docente_id, e)

    materia_id = horario.get("materia_id")
    if materia_id:
        try:
            materia = db["materias"].find_one({"_id": ObjectId(materia_id)})
            if materia:
                materia["_id"] = str(materia["_id"])
                horario["materia"] = materia
        except (InvalidId, Exception) as e:
            logger.warning("No se pudo poblar materia %s: %s", materia_id, e)

    return horario


def get_all_horarios(
    dia: str | None = None,
    materia_id: str | None = None,
    docente_id: str | None = None,
) -> list[dict]:
    filters = {}
    if dia:
        filters["dia"] = dia.lower()
    if materia_id:
        filters["materia_id"] = materia_id
    if docente_id:
        filters["docente_id"] = docente_id
    horarios = mongo_service.get_all(_col(), filters)
    return [_populate(h) for h in horarios]


def get_horario_by_id(horario_id: str) -> dict | None:
    horario = mongo_service.get_by_id(_col(), horario_id)
    return _populate(horario) if horario else None


def create_horario(data: dict) -> dict:
    horario = mongo_service.create(_col(), data)
    return _populate(horario)


def update_horario(horario_id: str, data: dict) -> dict | None:
    horario = mongo_service.update(_col(), horario_id, data)
    return _populate(horario) if horario else None


def delete_horario(horario_id: str) -> bool:
    return mongo_service.delete(_col(), horario_id)