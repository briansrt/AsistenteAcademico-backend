import logging
from flask import Blueprint, request, jsonify
from services import horarios_service, docentes_service, materias_service
from utils.validators import validate_json
from utils.auth_middleware import require_admin

horarios_bp = Blueprint("horarios", __name__, url_prefix="/horarios")
logger = logging.getLogger(__name__)

CAMPOS = ["docente_id", "materia_id", "dia", "hora_inicio", "hora_fin", "aula"]


@horarios_bp.get("/")
def get_horarios():
    dia = request.args.get("dia")
    materia_id = request.args.get("materia_id")
    return jsonify(horarios_service.get_all_horarios(dia=dia, materia_id=materia_id)), 200


@horarios_bp.get("/<horario_id>")
def get_horario(horario_id: str):
    horario = horarios_service.get_horario_by_id(horario_id)
    if not horario:
        return jsonify({"error": "Horario no encontrado"}), 404
    return jsonify(horario), 200


@horarios_bp.post("/")
@require_admin
@validate_json("docente_id", "materia_id", "dia", "hora_inicio", "hora_fin", "aula")
def create_horario():
    body = request.get_json()

    if not docentes_service.get_docente_by_id(body["docente_id"]):
        return jsonify({"error": "Docente no encontrado"}), 404
    if not materias_service.get_materia_by_id(body["materia_id"]):
        return jsonify({"error": "Materia no encontrada"}), 404

    data = {c: body[c] for c in CAMPOS}
    return jsonify(horarios_service.create_horario(data)), 201


@horarios_bp.put("/<horario_id>")
@require_admin
def update_horario(horario_id: str):
    if not request.is_json:
        return jsonify({"error": "El cuerpo debe ser JSON"}), 400
    body = request.get_json()
    campos_validos = {k: v for k, v in body.items() if k in CAMPOS}
    if not campos_validos:
        return jsonify({"error": "No hay campos válidos para actualizar"}), 400

    if "docente_id" in campos_validos and not docentes_service.get_docente_by_id(campos_validos["docente_id"]):
        return jsonify({"error": "Docente no encontrado"}), 404
    if "materia_id" in campos_validos and not materias_service.get_materia_by_id(campos_validos["materia_id"]):
        return jsonify({"error": "Materia no encontrada"}), 404

    horario = horarios_service.update_horario(horario_id, campos_validos)
    if not horario:
        return jsonify({"error": "Horario no encontrado"}), 404
    return jsonify(horario), 200


@horarios_bp.delete("/<horario_id>")
@require_admin
def delete_horario(horario_id: str):
    if not horarios_service.delete_horario(horario_id):
        return jsonify({"error": "Horario no encontrado"}), 404
    return jsonify({"message": "Horario eliminado correctamente"}), 200