import logging
from flask import Blueprint, jsonify

from services import metrics_service, rankings_service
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


@admin_bp.get("/metrics/temas-consultados")
@require_admin
def temas_consultados():
    """Ranking de temas más consultados en el chat (agrupado, sin texto literal)."""
    return jsonify(rankings_service.get_temas_consultados()), 200


@admin_bp.get("/metrics/catalogo-mas-buscado")
@require_admin
def catalogo_mas_buscado():
    """Docentes y materias que más aparecen en las consultas."""
    return jsonify(rankings_service.get_catalogo_mas_buscado()), 200


@admin_bp.get("/metrics/usuarios-activos")
@require_admin
def usuarios_activos():
    """Ranking de usuarios que más usan el asistente."""
    return jsonify(rankings_service.get_usuarios_activos()), 200


@admin_bp.get("/metrics/actividad-reciente")
@require_admin
def actividad_reciente():
    """Mensajes por día en las últimas dos semanas."""
    return jsonify(rankings_service.get_actividad_reciente()), 200
