import logging
from bson import ObjectId
from bson.errors import InvalidId
from database.connection import get_db
from services import mongo_service

logger = logging.getLogger(__name__)


def _col():
    return get_db()["horarios"]


def _populate(horario: dict) -> dict:
    """Agrega los datos completos de docente, materia y espacio al horario."""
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

    auditorio_id = horario.get("auditorio_id")
    if auditorio_id:
        try:
            auditorio = db["auditorios"].find_one({"_id": ObjectId(auditorio_id)})
            if auditorio:
                auditorio["_id"] = str(auditorio["_id"])
                horario["auditorio"] = auditorio
                # El texto de "aula" se sincroniza con el nombre real del espacio
                # para que los horarios antiguos y nuevos se muestren igual.
                horario["aula"] = auditorio["nombre"]
        except (InvalidId, Exception) as e:
            logger.warning("No se pudo poblar auditorio %s: %s", auditorio_id, e)

    return horario


def _a_minutos(hora: str) -> int | None:
    """Convierte 'HH:MM' a minutos desde medianoche. None si el formato es inválido."""
    try:
        h, m = hora.split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return None


def _se_solapan(inicio_a: str, fin_a: str, inicio_b: str, fin_b: str) -> bool:
    """True si dos rangos horarios se cruzan. Terminar justo cuando otro empieza no cuenta."""
    ia, fa = _a_minutos(inicio_a), _a_minutos(fin_a)
    ib, fb = _a_minutos(inicio_b), _a_minutos(fin_b)
    if None in (ia, fa, ib, fb):
        return False
    return ia < fb and ib < fa


def buscar_conflicto(data: dict, excluir_id: str | None = None) -> str | None:
    """Busca choques de horario para el espacio y el docente indicados.

    Devuelve un mensaje describiendo el conflicto, o None si no hay ninguno.
    `excluir_id` evita que un horario choque consigo mismo al editarlo.
    """
    dia = (data.get("dia") or "").lower()
    inicio, fin = data.get("hora_inicio"), data.get("hora_fin")
    if not dia or not inicio or not fin:
        return None

    for otro in mongo_service.get_all(_col(), {"dia": dia}):
        if excluir_id and otro.get("_id") == excluir_id:
            continue
        if not _se_solapan(inicio, fin, otro.get("hora_inicio", ""), otro.get("hora_fin", "")):
            continue

        rango = f"{otro.get('hora_inicio')}–{otro.get('hora_fin')}"

        auditorio_id = data.get("auditorio_id")
        if auditorio_id and otro.get("auditorio_id") == auditorio_id:
            poblado = _populate(dict(otro))
            espacio = poblado.get("auditorio", {}).get("nombre", "el espacio")
            materia = poblado.get("materia", {}).get("nombre", "otra clase")
            return f"{espacio} ya está ocupado el {dia} de {rango} por {materia}"

        docente_id = data.get("docente_id")
        if docente_id and otro.get("docente_id") == docente_id:
            poblado = _populate(dict(otro))
            docente = poblado.get("docente", {}).get("nombre", "El docente")
            materia = poblado.get("materia", {}).get("nombre", "otra clase")
            return f"{docente} ya tiene clase el {dia} de {rango} ({materia})"

    return None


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


def get_disponibilidad(dia: str, hora_inicio: str, hora_fin: str) -> dict:
    """Clasifica los espacios en libres y ocupados para un día y rango horario."""
    db = get_db()
    ocupados_por_id: dict[str, dict] = {}

    for h in mongo_service.get_all(_col(), {"dia": (dia or "").lower()}):
        if not _se_solapan(hora_inicio, hora_fin, h.get("hora_inicio", ""), h.get("hora_fin", "")):
            continue
        auditorio_id = h.get("auditorio_id")
        if auditorio_id:
            poblado = _populate(dict(h))
            ocupados_por_id[auditorio_id] = {
                "materia": poblado.get("materia", {}).get("nombre", "Clase"),
                "docente": poblado.get("docente", {}).get("nombre", "—"),
                "hora_inicio": h.get("hora_inicio"),
                "hora_fin": h.get("hora_fin"),
            }

    libres, ocupados = [], []
    for auditorio in mongo_service.get_all(db["auditorios"], {}):
        ocupacion = ocupados_por_id.get(auditorio["_id"])
        if ocupacion:
            ocupados.append({**auditorio, "ocupado_por": ocupacion})
        else:
            libres.append(auditorio)

    return {"libres": libres, "ocupados": ocupados}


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