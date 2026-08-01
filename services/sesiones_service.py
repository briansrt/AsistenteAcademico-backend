import logging
from datetime import datetime, timedelta
from bson import ObjectId
from database.connection import get_db
from services.mongo_service import serialize_doc

logger = logging.getLogger(__name__)

INACTIVIDAD_MINUTOS = 30
MAX_MENSAJES = 20


def _col():
    return get_db()["sesiones"]


def _guardar_y_eliminar_sesion(sesion: dict) -> None:
    """Guarda la sesión como conversación histórica y la elimina."""
    from services.conversaciones_service import guardar_conversacion
    mensajes = sesion.get("mensajes", [])
    if mensajes:
        guardar_conversacion(sesion["usuario_id"], mensajes)
    _col().delete_one({"_id": ObjectId(str(sesion["_id"]))})


def obtener_o_crear_sesion(usuario_id: str) -> dict:
    """Devuelve la sesión activa del usuario o crea una nueva.
    Si existe una sesión expirada, la guarda como historial antes de crear la nueva."""
    limite = datetime.utcnow() - timedelta(minutes=INACTIVIDAD_MINUTOS)

    # Buscar sesión activa
    sesion_activa = _col().find_one({
        "usuario_id": usuario_id,
        "actualizada_en": {"$gte": limite},
    })

    if sesion_activa:
        return serialize_doc(sesion_activa)

    # Guardar sesiones expiradas antes de crear la nueva
    sesiones_expiradas = list(_col().find({
        "usuario_id": usuario_id,
        "actualizada_en": {"$lt": limite},
    }))
    for sesion in sesiones_expiradas:
        _guardar_y_eliminar_sesion(sesion)

    nueva = {
        "usuario_id": usuario_id,
        "mensajes": [],
        "creada_en": datetime.utcnow(),
        "actualizada_en": datetime.utcnow(),
    }
    result = _col().insert_one(nueva)
    nueva["_id"] = str(result.inserted_id)
    return nueva


def agregar_mensaje(sesion_id: str, rol: str, contenido: str) -> None:
    """Agrega un mensaje al historial de la sesión."""
    mensaje = {
        "rol": rol,
        "contenido": contenido,
        "timestamp": datetime.utcnow(),
    }
    _col().update_one(
        {"_id": ObjectId(sesion_id)},
        {
            "$push": {
                "mensajes": {
                    "$each": [mensaje],
                    "$slice": -MAX_MENSAJES,
                }
            },
            "$set": {"actualizada_en": datetime.utcnow()},
        },
    )


def obtener_historial(sesion_id: str) -> list[dict]:
    """Devuelve el historial de mensajes formateado para Claude."""
    sesion = _col().find_one({"_id": ObjectId(sesion_id)})
    if not sesion:
        return []
    return [
        {"role": m["rol"], "content": m["contenido"]}
        for m in sesion.get("mensajes", [])
    ]


def cerrar_sesion(usuario_id: str) -> None:
    """Guarda la sesión activa como conversación histórica y la elimina."""
    limite = datetime.utcnow() - timedelta(minutes=INACTIVIDAD_MINUTOS)
    sesiones = list(_col().find({
        "usuario_id": usuario_id,
        "actualizada_en": {"$gte": limite},
    }))
    for sesion in sesiones:
        _guardar_y_eliminar_sesion(sesion)