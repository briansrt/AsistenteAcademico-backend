import logging
from flask import Blueprint, request, jsonify
from services import docentes_service
from utils.validators import validate_json, validate_email
from utils.auth_middleware import require_admin

docentes_bp = Blueprint("docentes", __name__, url_prefix="/docentes")
logger = logging.getLogger(__name__)

CAMPOS = ["nombre", "correo", "departamento"]


@docentes_bp.get("/")
def get_docentes():
    return jsonify(docentes_service.get_all_docentes()), 200


@docentes_bp.get("/<docente_id>")
def get_docente(docente_id: str):
    docente = docentes_service.get_docente_by_id(docente_id)
    if not docente:
        return jsonify({"error": "Docente no encontrado"}), 404
    return jsonify(docente), 200


@docentes_bp.get("/<docente_id>/horarios")
def get_horarios_docente(docente_id: str):
    docente = docentes_service.get_docente_by_id(docente_id)
    if not docente:
        return jsonify({"error": "Docente no encontrado"}), 404
    return jsonify(docentes_service.get_horarios_by_docente(docente_id)), 200


@docentes_bp.post("/")
@require_admin
@validate_json("nombre", "correo", "departamento")
def create_docente():
    body = request.get_json()
    if not validate_email(body["correo"]):
        return jsonify({"error": "Formato de correo inválido"}), 400
    data = {c: body[c] for c in CAMPOS}
    return jsonify(docentes_service.create_docente(data)), 201


@docentes_bp.put("/<docente_id>")
@require_admin
def update_docente(docente_id: str):
    if not request.is_json:
        return jsonify({"error": "El cuerpo debe ser JSON"}), 400
    body = request.get_json()
    campos_validos = {k: v for k, v in body.items() if k in CAMPOS}
    if not campos_validos:
        return jsonify({"error": "No hay campos válidos para actualizar"}), 400
    docente = docentes_service.update_docente(docente_id, campos_validos)
    if not docente:
        return jsonify({"error": "Docente no encontrado"}), 404
    return jsonify(docente), 200


@docentes_bp.delete("/<docente_id>")
@require_admin
def delete_docente(docente_id: str):
    if not docentes_service.delete_docente(docente_id):
        return jsonify({"error": "Docente no encontrado"}), 404
    return jsonify({"message": "Docente eliminado correctamente"}), 200