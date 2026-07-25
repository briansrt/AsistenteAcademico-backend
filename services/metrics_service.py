import logging
from datetime import datetime, timedelta

from database.connection import get_db

logger = logging.getLogger(__name__)


def _db():
    return get_db()


def get_metrics() -> dict:
    """Reúne las métricas globales del sistema para el panel de administración."""
    db = _db()

    total_usuarios = db["usuarios"].count_documents({})
    total_admins = db["usuarios"].count_documents({"rol": "admin"})
    total_estudiantes = db["usuarios"].count_documents({"rol": "usuario"})

    total_docentes = db["docentes"].count_documents({})
    total_materias = db["materias"].count_documents({})
    total_horarios = db["horarios"].count_documents({})
    total_auditorios = db["auditorios"].count_documents({})

    auditorios_videobeam = db["auditorios"].count_documents({"videobeam": True})
    auditorios_aire = db["auditorios"].count_documents({"aire": True})

    total_sesiones = db["sesiones"].count_documents({})
    limite_activas = datetime.utcnow() - timedelta(minutes=30)
    sesiones_activas = db["sesiones"].count_documents(
        {"actualizada_en": {"$gte": limite_activas}}
    )

    total_mensajes = _contar_mensajes(db)

    return {
        "usuarios": {
            "total": total_usuarios,
            "admins": total_admins,
            "estudiantes": total_estudiantes,
        },
        "catalogo": {
            "docentes": total_docentes,
            "materias": total_materias,
            "horarios": total_horarios,
            "auditorios": total_auditorios,
        },
        "auditorios": {
            "total": total_auditorios,
            "con_videobeam": auditorios_videobeam,
            "con_aire": auditorios_aire,
        },
        "chat": {
            "sesiones_totales": total_sesiones,
            "sesiones_activas": sesiones_activas,
            "mensajes_totales": total_mensajes,
        },
        "generado_en": datetime.utcnow().isoformat() + "Z",
    }


def _contar_mensajes(db) -> int:
    """Suma el número de mensajes en todas las sesiones vía agregación."""
    pipeline = [
        {"$project": {"n": {"$size": {"$ifNull": ["$mensajes", []]}}}},
        {"$group": {"_id": None, "total": {"$sum": "$n"}}},
    ]
    resultado = list(db["sesiones"].aggregate(pipeline))
    return resultado[0]["total"] if resultado else 0


def get_horarios_por_dia() -> list[dict]:
    """Distribución de clases por día de la semana (para gráficas)."""
    db = _db()
    pipeline = [
        {"$group": {"_id": "$dia", "total": {"$sum": 1}}},
        {"$sort": {"total": -1}},
    ]
    resultado = db["horarios"].aggregate(pipeline)
    return [{"dia": r["_id"], "total": r["total"]} for r in resultado]


def get_materias_por_programa() -> list[dict]:
    """Distribución de materias por programa académico (para gráficas)."""
    db = _db()
    pipeline = [
        {"$group": {"_id": "$programa", "total": {"$sum": 1}}},
        {"$sort": {"total": -1}},
    ]
    resultado = db["materias"].aggregate(pipeline)
    return [{"programa": r["_id"] or "Sin programa", "total": r["total"]} for r in resultado]
