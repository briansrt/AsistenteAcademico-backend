from database.connection import get_db
from services import mongo_service


def _col():
    return get_db()["materias"]


def get_all_materias(programa: str | None = None) -> list[dict]:
    filters = {}
    if programa:
        filters["programa"] = {"$regex": programa, "$options": "i"}
    return mongo_service.get_all(_col(), filters)


def get_materia_by_id(materia_id: str) -> dict | None:
    return mongo_service.get_by_id(_col(), materia_id)


def create_materia(data: dict) -> dict:
    return mongo_service.create(_col(), data)


def update_materia(materia_id: str, data: dict) -> dict | None:
    return mongo_service.update(_col(), materia_id, data)


def delete_materia(materia_id: str) -> bool:
    return mongo_service.delete(_col(), materia_id)