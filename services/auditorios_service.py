from database.connection import get_db
from services import mongo_service


def _col():
    return get_db()["auditorios"]


def get_all_auditorios(videobeam: bool | None = None, aire: bool | None = None) -> list[dict]:
    filters = {}
    if videobeam is not None:
        filters["videobeam"] = videobeam
    if aire is not None:
        filters["aire"] = aire
    return mongo_service.get_all(_col(), filters)


def get_auditorio_by_id(auditorio_id: str) -> dict | None:
    return mongo_service.get_by_id(_col(), auditorio_id)


def create_auditorio(data: dict) -> dict:
    return mongo_service.create(_col(), data)


def update_auditorio(auditorio_id: str, data: dict) -> dict | None:
    return mongo_service.update(_col(), auditorio_id, data)


def delete_auditorio(auditorio_id: str) -> bool:
    return mongo_service.delete(_col(), auditorio_id)