import logging
from flask import Blueprint, request, jsonify
from services import materias_service
from utils.validators import validate_json
from utils.auth_middleware import require_admin

materias_bp = Blueprint("materias", __name__, url_prefix="/materias")
logger = logging.getLogger(__name__)

CAMPOS = ["nombre", "codigo", "programa"]


@materias_bp.get("/")
def get_materias():
    programa = request.args.get("programa")
    return jsonify(materias_service.get_all_materias(programa=programa)), 200


@materias_bp.get("/<materia_id>")
def get_materia(materia_id: str):
    materia = materias_service.get_materia_by_id(materia_id)
    if not materia:
        return jsonify({"error": "Materia no encontrada"}), 404
    return jsonify(materia), 200


@materias_bp.post("/")
@require_admin
@validate_json("nombre", "codigo", "programa")
def create_materia():
    body = request.get_json()
    data = {c: body[c] for c in CAMPOS}
    return jsonify(materias_service.create_materia(data)), 201


@materias_bp.put("/<materia_id>")
@require_admin
def update_materia(materia_id: str):
    if not request.is_json:
        return jsonify({"error": "El cuerpo debe ser JSON"}), 400
    body = request.get_json()
    campos_validos = {k: v for k, v in body.items() if k in CAMPOS}
    if not campos_validos:
        return jsonify({"error": "No hay campos válidos para actualizar"}), 400
    materia = materias_service.update_materia(materia_id, campos_validos)
    if not materia:
        return jsonify({"error": "Materia no encontrada"}), 404
    return jsonify(materia), 200


@materias_bp.delete("/<materia_id>")
@require_admin
def delete_materia(materia_id: str):
    if not materias_service.delete_materia(materia_id):
        return jsonify({"error": "Materia no encontrada"}), 404
    return jsonify({"message": "Materia eliminada correctamente"}), 200