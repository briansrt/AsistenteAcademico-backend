import logging
from flask import Blueprint, jsonify, g
from services import conversaciones_service
from utils.auth_middleware import require_token

conversaciones_bp = Blueprint("conversaciones", __name__, url_prefix="/conversaciones")
logger = logging.getLogger(__name__)


@conversaciones_bp.get("/")
@require_token
def listar():
    """Lista las conversaciones del usuario autenticado (sin mensajes, solo metadata)."""
    usuario_id = g.usuario["sub"]
    return jsonify(conversaciones_service.listar_conversaciones(usuario_id)), 200


@conversaciones_bp.get("/<conversacion_id>")
@require_token
def obtener(conversacion_id: str):
    """Devuelve una conversación completa con todos sus mensajes."""
    usuario_id = g.usuario["sub"]
    conv = conversaciones_service.obtener_conversacion(conversacion_id, usuario_id)
    if not conv:
        return jsonify({"error": "Conversación no encontrada"}), 404
    return jsonify(conv), 200


@conversaciones_bp.delete("/<conversacion_id>")
@require_token
def eliminar(conversacion_id: str):
    """Elimina una conversación del usuario."""
    usuario_id = g.usuario["sub"]
    if not conversaciones_service.eliminar_conversacion(conversacion_id, usuario_id):
        return jsonify({"error": "Conversación no encontrada"}), 404
    return jsonify({"message": "Conversación eliminada correctamente"}), 200