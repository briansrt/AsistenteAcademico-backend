import logging
from datetime import datetime, timedelta
from bson import ObjectId
from database.connection import get_db
from services.mongo_service import serialize_doc

logger = logging.getLogger(__name__)

# Sesión expira si no hay actividad en 30 minutos
INACTIVIDAD_MINUTOS = 30
# Máximo de mensajes a conservar en sesión (para no inflar el contexto)
MAX_MENSAJES = 20


def _col():
    return get_db()["sesiones"]


def obtener_o_crear_sesion(usuario_id: str) -> dict:
    """Devuelve la sesión activa del usuario o crea una nueva."""
    limite = datetime.utcnow() - timedelta(minutes=INACTIVIDAD_MINUTOS)

    sesion = _col().find_one({
        "usuario_id": usuario_id,
        "actualizada_en": {"$gte": limite},
    })

    if sesion:
        return serialize_doc(sesion)

    # Crear nueva sesión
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
                    "$slice": -MAX_MENSAJES,  # conserva solo los últimos N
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
    """Elimina la sesión activa del usuario."""
    limite = datetime.utcnow() - timedelta(minutes=INACTIVIDAD_MINUTOS)
    _col().delete_many({
        "usuario_id": usuario_id,
        "actualizada_en": {"$gte": limite},
    })