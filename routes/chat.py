import logging
from flask import Blueprint, request, jsonify, g
from services import horarios_service, docentes_service, auditorios_service, materias_service
from services.ai_service import ask_claude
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
    body = request.get_json()
    user_message: str = body["message"].strip()
    if not user_message:
        return jsonify({"error": "El mensaje no puede estar vacío"}), 400

    usuario_id = g.usuario["sub"]

    try:
        # 1. Obtener o crear sesión activa (memoria corta)
        sesion = sesiones_service.obtener_o_crear_sesion(usuario_id)
        sesion_id = sesion["_id"]

        # 2. Recuperar historial de la sesión
        historial = sesiones_service.obtener_historial(sesion_id)

        # 3. Recuperar memoria larga del usuario
        memoria_larga = memoria_service.obtener_memoria(usuario_id)

        # 4. Construir contexto de BD
        context = _build_context()

        # 5. Consultar a Claude con todo el contexto
        respuesta = ask_claude(
            user_message=user_message,
            context=context,
            historial=historial,
            memoria_larga=memoria_larga,
        )

        # 6. Guardar ambos mensajes en la sesión
        sesiones_service.agregar_mensaje(sesion_id, "user", user_message)
        sesiones_service.agregar_mensaje(sesion_id, "assistant", respuesta)

        # 7. Actualizar memoria larga si hay suficientes mensajes
        historial_actualizado = sesiones_service.obtener_historial(sesion_id)
        memoria_service.actualizar_memoria_desde_sesion(usuario_id, historial_actualizado)

        return jsonify({"response": respuesta}), 200

    except Exception as e:
        logger.error("Error en /chat: %s", e)
        return jsonify({"error": "Error interno del servidor"}), 500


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
    get_db = __import__("database.connection", fromlist=["get_db"]).get_db
    get_db()["memorias"].delete_one({"usuario_id": usuario_id})
    return jsonify({"message": "Memoria eliminada correctamente"}), 200


@chat_bp.get("/memoria")
@require_token
def ver_memoria():
    """Devuelve la memoria a largo plazo del usuario actual."""
    usuario_id = g.usuario["sub"]
    contenido = memoria_service.obtener_memoria(usuario_id)
    return jsonify({"memoria": contenido or None}), 200