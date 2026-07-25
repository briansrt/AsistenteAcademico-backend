import logging
from flask import Blueprint, jsonify

from services import metrics_service
from utils.auth_middleware import require_admin

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
logger = logging.getLogger(__name__)


@admin_bp.get("/metrics")
@require_admin
def get_metrics():
    """Métricas globales del sistema. Solo accesible por administradores."""
    return jsonify(metrics_service.get_metrics()), 200


@admin_bp.get("/metrics/horarios-por-dia")
@require_admin
def horarios_por_dia():
    """Distribución de clases por día de la semana."""
    return jsonify(metrics_service.get_horarios_por_dia()), 200


@admin_bp.get("/metrics/materias-por-programa")
@require_admin
def materias_por_programa():
    """Distribución de materias por programa académico."""
    return jsonify(metrics_service.get_materias_por_programa()), 200
