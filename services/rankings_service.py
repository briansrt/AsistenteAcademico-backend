import logging
import re
import unicodedata
from datetime import datetime, timedelta

from database.connection import get_db

logger = logging.getLogger(__name__)

# Temas detectables en las consultas de los estudiantes. Se agrupa por
# categoría (no se expone el texto literal de las preguntas) para que el
# panel muestre tendencias sin revelar información personal.
TEMAS: dict[str, tuple[str, ...]] = {
    "Horarios": ("horario", "clase", "clases", "hora", "cuando", "dia", "semana"),
    "Docentes": ("docente", "profe", "profesor", "profesora", "maestro", "tutor"),
    "Auditorios": ("auditorio", "aula", "salon", "videobeam", "sala", "capacidad"),
    "Materias": ("materia", "asignatura", "curso", "programa", "credito", "creditos"),
    "Trámites": ("matricula", "matricular", "tramite", "inscripcion", "certificado",
                 "pago", "recibo", "documento", "carnet"),
    "Ubicaciones": ("donde", "queda", "ubicacion", "bloque", "piso", "edificio",
                    "bienestar", "biblioteca", "cafeteria"),
}


def _db():
    return get_db()


def _normalizar(texto: str) -> str:
    """Pasa a minúsculas y quita acentos para comparar palabras clave."""
    sin_acentos = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sin_acentos if not unicodedata.combining(c))


def _mensajes_de_usuarios() -> list[str]:
    """Reúne el contenido de los mensajes escritos por usuarios.

    Recorre tanto las sesiones activas como las conversaciones archivadas,
    para que el ranking no se reinicie al cerrar una conversación.
    """
    db = _db()
    mensajes: list[str] = []

    for coleccion in ("sesiones", "conversaciones"):
        for doc in db[coleccion].find({}, {"mensajes": 1}):
            for m in doc.get("mensajes", []):
                if m.get("rol") == "user" and m.get("contenido"):
                    mensajes.append(m["contenido"])

    return mensajes


def get_temas_consultados() -> list[dict]:
    """Ranking de temas más consultados por los estudiantes (anonimizado)."""
    mensajes = _mensajes_de_usuarios()
    conteo = {tema: 0 for tema in TEMAS}

    for mensaje in mensajes:
        texto = _normalizar(mensaje)
        palabras = set(re.findall(r"\w+", texto))
        for tema, claves in TEMAS.items():
            if palabras & set(claves):
                conteo[tema] += 1

    resultado = [
        {"tema": tema, "total": total}
        for tema, total in conteo.items()
        if total > 0
    ]
    resultado.sort(key=lambda r: r["total"], reverse=True)
    return resultado


def _contar_menciones(mensajes: list[str], nombres: list[dict], campo: str) -> list[dict]:
    """Cuenta en cuántos mensajes aparece cada nombre del catálogo."""
    textos = [_normalizar(m) for m in mensajes]
    resultado = []

    for item in nombres:
        nombre = item.get(campo)
        if not nombre:
            continue

        # Se busca por palabras significativas del nombre (>3 letras) para
        # que "Ingeniería de Software" también cuente como "software".
        claves = [p for p in _normalizar(nombre).split() if len(p) > 3]
        if not claves:
            continue

        total = sum(1 for t in textos if any(c in t for c in claves))
        if total > 0:
            resultado.append({"nombre": nombre, "total": total})

    resultado.sort(key=lambda r: r["total"], reverse=True)
    return resultado[:5]


def get_catalogo_mas_buscado() -> dict:
    """Docentes y materias que más aparecen en las consultas."""
    db = _db()
    mensajes = _mensajes_de_usuarios()

    docentes = list(db["docentes"].find({}, {"nombre": 1}))
    materias = list(db["materias"].find({}, {"nombre": 1}))

    return {
        "docentes": _contar_menciones(mensajes, docentes, "nombre"),
        "materias": _contar_menciones(mensajes, materias, "nombre"),
    }


def get_usuarios_activos(limite: int = 5) -> list[dict]:
    """Ranking de estudiantes que más usan el asistente."""
    db = _db()
    actividad: dict[str, dict] = {}

    def _acumular(coleccion: str, campo_fecha: str, es_conversacion: bool) -> None:
        for doc in db[coleccion].find({}, {"usuario_id": 1, "mensajes": 1, campo_fecha: 1}):
            uid = doc.get("usuario_id")
            if not uid:
                continue

            registro = actividad.setdefault(
                uid, {"mensajes": 0, "conversaciones": 0, "ultima": None}
            )
            registro["mensajes"] += len(doc.get("mensajes", []))
            if es_conversacion:
                registro["conversaciones"] += 1

            fecha = doc.get(campo_fecha)
            if fecha and (registro["ultima"] is None or fecha > registro["ultima"]):
                registro["ultima"] = fecha

    _acumular("conversaciones", "creada_en", es_conversacion=True)
    _acumular("sesiones", "actualizada_en", es_conversacion=False)

    resultado = []
    for uid, datos in actividad.items():
        usuario = _buscar_usuario(db, uid)
        if not usuario:
            continue
        resultado.append({
            "nombre": usuario.get("nombre", "Usuario"),
            "correo": usuario.get("correo", ""),
            "rol": usuario.get("rol", "usuario"),
            "conversaciones": datos["conversaciones"],
            "mensajes": datos["mensajes"],
            "ultima_actividad": (
                datos["ultima"].isoformat() + "Z" if datos["ultima"] else None
            ),
        })

    resultado.sort(key=lambda r: (r["mensajes"], r["conversaciones"]), reverse=True)
    return resultado[:limite]


def _buscar_usuario(db, usuario_id: str) -> dict | None:
    """Busca un usuario por su id, tolerando ids inválidos."""
    from bson import ObjectId
    try:
        return db["usuarios"].find_one(
            {"_id": ObjectId(usuario_id)}, {"nombre": 1, "correo": 1, "rol": 1}
        )
    except Exception:
        return None


def get_actividad_reciente(dias: int = 14) -> list[dict]:
    """Mensajes por día en los últimos N días (incluye días sin actividad)."""
    db = _db()
    desde = datetime.utcnow() - timedelta(days=dias - 1)
    desde = desde.replace(hour=0, minute=0, second=0, microsecond=0)

    conteo: dict[str, int] = {}
    for i in range(dias):
        clave = (desde + timedelta(days=i)).strftime("%Y-%m-%d")
        conteo[clave] = 0

    for coleccion, campo in (("conversaciones", "creada_en"), ("sesiones", "actualizada_en")):
        for doc in db[coleccion].find({campo: {"$gte": desde}}, {"mensajes": 1, campo: 1}):
            fecha = doc.get(campo)
            if not fecha:
                continue
            clave = fecha.strftime("%Y-%m-%d")
            if clave in conteo:
                conteo[clave] += len(doc.get("mensajes", []))

    return [{"fecha": fecha, "total": total} for fecha, total in conteo.items()]
