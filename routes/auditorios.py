import logging
from flask import Blueprint, request, jsonify
from services import auditorios_service
from utils.validators import validate_json
from utils.auth_middleware import require_admin

auditorios_bp = Blueprint("auditorios", __name__, url_prefix="/auditorios")
logger = logging.getLogger(__name__)

CAMPOS = ["nombre", "capacidad", "videobeam", "aire"]


def _parse_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    return value.lower() in ("true", "1", "si", "sí")


@auditorios_bp.get("/")
def get_auditorios():
    videobeam = _parse_bool(request.args.get("videobeam"))
    aire = _parse_bool(request.args.get("aire"))
    return jsonify(auditorios_service.get_all_auditorios(videobeam=videobeam, aire=aire)), 200


@auditorios_bp.get("/<auditorio_id>")
def get_auditorio(auditorio_id: str):
    auditorio = auditorios_service.get_auditorio_by_id(auditorio_id)
    if not auditorio:
        return jsonify({"error": "Auditorio no encontrado"}), 404
    return jsonify(auditorio), 200


@auditorios_bp.post("/")
@require_admin
@validate_json("nombre", "capacidad", "videobeam", "aire")
def create_auditorio():
    body = request.get_json()
    data = {
        "nombre": str(body["nombre"]),
        "capacidad": int(body["capacidad"]),
        "videobeam": bool(body["videobeam"]),
        "aire": bool(body["aire"]),
    }
    return jsonify(auditorios_service.create_auditorio(data)), 201


@auditorios_bp.put("/<auditorio_id>")
@require_admin
def update_auditorio(auditorio_id: str):
    if not request.is_json:
        return jsonify({"error": "El cuerpo debe ser JSON"}), 400
    body = request.get_json()
    campos_validos = {k: v for k, v in body.items() if k in CAMPOS}
    if not campos_validos:
        return jsonify({"error": "No hay campos válidos para actualizar"}), 400
    auditorio = auditorios_service.update_auditorio(auditorio_id, campos_validos)
    if not auditorio:
        return jsonify({"error": "Auditorio no encontrado"}), 404
    return jsonify(auditorio), 200


@auditorios_bp.delete("/<auditorio_id>")
@require_admin
def delete_auditorio(auditorio_id: str):
    if not auditorios_service.delete_auditorio(auditorio_id):
        return jsonify({"error": "Auditorio no encontrado"}), 404
    return jsonify({"message": "Auditorio eliminado correctamente"}), 200