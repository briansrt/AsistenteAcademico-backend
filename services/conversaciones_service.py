import logging
from datetime import datetime
from bson import ObjectId
from database.connection import get_db
from services.mongo_service import serialize_doc

logger = logging.getLogger(__name__)

MIN_MENSAJES_PARA_GUARDAR = 2


def _col():
    return get_db()["conversaciones"]


def _generar_titulo(mensajes: list[dict]) -> str:
    """Genera un título corto usando el primer mensaje del usuario."""
    from services.ai_service import ask_claude_raw

    primer_mensaje = next(
        (m["contenido"] for m in mensajes if m["rol"] == "user"), None
    )
    if not primer_mensaje:
        return "Conversación"

    # Si el mensaje es corto, usarlo directamente como título
    if len(primer_mensaje) <= 50:
        return primer_mensaje.strip()

    try:
        titulo = ask_claude_raw(
            f"Resume en máximo 6 palabras, sin puntuación al final, este mensaje: \"{primer_mensaje}\""
        )
        return titulo.strip()[:60]
    except Exception:
        return primer_mensaje[:50].strip() + "..."


def guardar_conversacion(usuario_id: str, mensajes: list[dict]) -> dict | None:
    """Guarda una conversación si tiene suficientes mensajes. Devuelve el documento creado."""
    if len(mensajes) < MIN_MENSAJES_PARA_GUARDAR:
        return None

    titulo = _generar_titulo(mensajes)

    doc = {
        "usuario_id": usuario_id,
        "titulo": titulo,
        "mensajes": mensajes,
        "creada_en": datetime.utcnow(),
    }
    result = _col().insert_one(doc)
    doc["_id"] = str(result.inserted_id)
    logger.info("Conversación guardada para usuario %s: %s", usuario_id, titulo)
    return doc


def listar_conversaciones(usuario_id: str) -> list[dict]:
    """Lista las conversaciones del usuario, ordenadas de más reciente a más antigua."""
    docs = _col().find(
        {"usuario_id": usuario_id},
        {"mensajes": 0},  # excluir mensajes para respuesta ligera
    ).sort("creada_en", -1).limit(50)
    return [serialize_doc(d) for d in docs]


def obtener_conversacion(conversacion_id: str, usuario_id: str) -> dict | None:
    """Devuelve una conversación completa si pertenece al usuario."""
    try:
        doc = _col().find_one({
            "_id": ObjectId(conversacion_id),
            "usuario_id": usuario_id,
        })
        return serialize_doc(doc) if doc else None
    except Exception:
        return None


def eliminar_conversacion(conversacion_id: str, usuario_id: str) -> bool:
    """Elimina una conversación si pertenece al usuario."""
    try:
        result = _col().delete_one({
            "_id": ObjectId(conversacion_id),
            "usuario_id": usuario_id,
        })
        return result.deleted_count > 0
    except Exception:
        return False