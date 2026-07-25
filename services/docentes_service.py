from database.connection import get_db
from services import mongo_service


def _col():
    return get_db()["docentes"]


def get_all_docentes() -> list[dict]:
    return mongo_service.get_all(_col())


def get_docente_by_id(docente_id: str) -> dict | None:
    return mongo_service.get_by_id(_col(), docente_id)


def get_horarios_by_docente(docente_id: str) -> list[dict]:
    from services.horarios_service import get_all_horarios
    return get_all_horarios(docente_id=docente_id)


def create_docente(data: dict) -> dict:
    return mongo_service.create(_col(), data)


def update_docente(docente_id: str, data: dict) -> dict | None:
    return mongo_service.update(_col(), docente_id, data)


def delete_docente(docente_id: str) -> bool:
    return mongo_service.delete(_col(), docente_id)