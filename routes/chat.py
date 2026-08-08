import json
import logging
from flask import Blueprint, request, jsonify, g, Response, stream_with_context
from services import horarios_service, docentes_service, auditorios_service, materias_service
from services.ai_service import ask_claude, ask_claude_stream
from services import sesiones_service, memoria_service
from utils.validators import validate_json
from utils.auth_middleware import require_token

chat_bp = Blueprint("chat", __name__, url_prefix="/chat")
logger = logging.getLogger(__name__)


def _build_context() -> str:
    horarios = horarios_service.get_all_horarios()
    docentes = docentes_service.get_all_docentes()
    auditorios = auditorios_service.get_all_auditorios()
    materias = materias_service.get_all_materias()
    return (
        f"DOCENTES: {docentes}\n"
        f"HORARIOS: {horarios}\n"
        f"AUDITORIOS: {auditorios}\n"
        f"MATERIAS: {materias}"
    )


@chat_bp.post("/")
@require_token
@validate_json("message")
def chat():
    """
    Endpoint de chat con streaming via Server-Sent Events (SSE).

    El cliente debe leer el stream con EventSource o fetch+ReadableStream.
    Cada chunk llega como: data: {"chunk": "texto"}\n\n
    Al finalizar llega: data: {"done": true}\n\n
    En caso de error llega: data: {"error": "mensaje"}\n\n
    """
    body = request.get_json()
    user_message: str = body["message"].strip()
    if not user_message:
        return jsonify({"error": "El mensaje no puede estar vacío"}), 400

    usuario_id = g.usuario["sub"]

    # Preparar contexto antes de iniciar el stream
    try:
        sesion = sesiones_service.obtener_o_crear_sesion(usuario_id)
        sesion_id = sesion["_id"]
        historial = sesiones_service.obtener_historial(sesion_id)
        memoria_larga = memoria_service.obtener_memoria(usuario_id)
        context = _build_context()
    except Exception as e:
        logger.error("Error preparando contexto para /chat: %s", e)
        return jsonify({"error": "Error interno del servidor"}), 500

    # El mensaje del usuario se guarda ANTES de abrir el stream: si el cliente
    # cierra la pestaña a mitad de la respuesta, la pregunta no se pierde.
    try:
        sesiones_service.agregar_mensaje(sesion_id, "user", user_message)
    except Exception as e:
        logger.error("No se pudo guardar el mensaje del usuario: %s", e)

    def generate():
        respuesta_completa = []

        try:
            for chunk in ask_claude_stream(
                user_message=user_message,
                context=context,
                historial=historial,
                memoria_larga=memoria_larga,
            ):
                respuesta_completa.append(chunk)
                yield f"data: {json.dumps({'chunk': chunk}, ensure_ascii=False)}\n\n"

            respuesta_final = "".join(respuesta_completa)
            sesiones_service.agregar_mensaje(sesion_id, "assistant", respuesta_final)

            # Actualizar memoria larga
            historial_actualizado = sesiones_service.obtener_historial(sesion_id)
            memoria_service.actualizar_memoria_desde_sesion(usuario_id, historial_actualizado)

            yield f"data: {json.dumps({'done': True})}\n\n"

        except GeneratorExit:
            # El cliente cortó la conexión: se guarda lo recibido hasta ahora
            # para que la respuesta parcial no desaparezca.
            parcial = "".join(respuesta_completa)
            if parcial:
                try:
                    sesiones_service.agregar_mensaje(sesion_id, "assistant", parcial)
                except Exception as e:
                    logger.error("No se pudo guardar la respuesta parcial: %s", e)
            raise

        except Exception as e:
            logger.error("Error en stream de /chat: %s", e)
            yield f"data: {json.dumps({'error': 'Error interno del servidor'})}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # desactiva buffering en Nginx
        },
    )


@chat_bp.delete("/sesion")
@require_token
def cerrar_sesion():
    """Cierra la sesión activa del usuario (reinicia la memoria corta)."""
    usuario_id = g.usuario["sub"]
    sesiones_service.cerrar_sesion(usuario_id)
    return jsonify({"message": "Sesión cerrada correctamente"}), 200


@chat_bp.delete("/memoria")
@require_token
def borrar_memoria():
    """Elimina la memoria a largo plazo del usuario."""
    usuario_id = g.usuario["sub"]
    from database.connection import get_db
    get_db()["memorias"].delete_one({"usuario_id": usuario_id})
    return jsonify({"message": "Memoria eliminada correctamente"}), 200


@chat_bp.get("/memoria")
@require_token
def ver_memoria():
    """Devuelve la memoria a largo plazo del usuario actual."""
    usuario_id = g.usuario["sub"]
    contenido = memoria_service.obtener_memoria(usuario_id)
    return jsonify({"memoria": contenido or None}), 200