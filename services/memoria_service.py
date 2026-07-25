import logging
from datetime import datetime
from database.connection import get_db
from services.mongo_service import serialize_doc

logger = logging.getLogger(__name__)

# Cuántos mensajes mínimos necesitamos para generar un resumen
MIN_MENSAJES_PARA_RESUMIR = 4


def _col():
    return get_db()["memorias"]


def obtener_memoria(usuario_id: str) -> str:
    """Devuelve el resumen de memoria a largo plazo del usuario."""
    memoria = _col().find_one({"usuario_id": usuario_id})
    if memoria:
        return memoria.get("contenido", "")
    return ""


def guardar_memoria(usuario_id: str, contenido: str) -> dict:
    """Crea o actualiza la memoria a largo plazo del usuario."""
    ahora = datetime.utcnow()
    memoria = _col().find_one_and_update(
        {"usuario_id": usuario_id},
        {
            "$set": {
                "contenido": contenido,
                "actualizada_en": ahora,
            },
            "$setOnInsert": {"creada_en": ahora},
        },
        upsert=True,
        return_document=True,
    )
    return serialize_doc(memoria)


def generar_resumen(historial: list[dict], memoria_anterior: str) -> str:
    """
    Usa Claude para generar un resumen del historial de conversación
    que se guardará como memoria a largo plazo.
    """
    from services.ai_service import ask_claude_raw

    if len(historial) < MIN_MENSAJES_PARA_RESUMIR:
        return memoria_anterior

    conversacion = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in historial
    )

    prompt = f"""Eres un sistema de memoria. Tu tarea es crear o actualizar un resumen conciso
de lo que el usuario ha compartido sobre sí mismo, sus preferencias o su contexto universitario.

MEMORIA ANTERIOR:
{memoria_anterior or "(sin memoria previa)"}

CONVERSACIÓN RECIENTE:
{conversacion}

Genera un resumen actualizado en español, máximo 200 palabras, en tercera persona.
Solo incluye información relevante y duradera (programa académico, preferencias, contexto personal).
No incluyas preguntas puntuales sobre horarios o datos que cambian constantemente."""

    try:
        return ask_claude_raw(prompt)
    except Exception as e:
        logger.error("Error al generar resumen de memoria: %s", e)
        return memoria_anterior


def actualizar_memoria_desde_sesion(usuario_id: str, historial: list[dict]) -> None:
    """Genera y guarda un resumen de la sesión en la memoria larga."""
    memoria_actual = obtener_memoria(usuario_id)
    nuevo_resumen = generar_resumen(historial, memoria_actual)
    if nuevo_resumen and nuevo_resumen != memoria_actual:
        guardar_memoria(usuario_id, nuevo_resumen)
        logger.info("Memoria actualizada para usuario %s", usuario_id)