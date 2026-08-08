import logging
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from config import Config
from database.connection import get_db
from services.mongo_service import serialize_doc

logger = logging.getLogger(__name__)

TOKEN_EXPIRY_HOURS = 24


def _col():
    return get_db()["usuarios"]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def generate_token(usuario: dict) -> str:
    payload = {
        "sub": str(usuario["_id"]),
        "correo": usuario["correo"],
        "rol": usuario["rol"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRY_HOURS),
    }
    return jwt.encode(payload, Config.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict:
    return jwt.decode(token, Config.JWT_SECRET, algorithms=["HS256"])


def register(nombre: str, correo: str, password: str, rol: str = "usuario") -> dict | None:
    if _col().find_one({"correo": correo}):
        return None

    data = {
        "nombre": nombre,
        "correo": correo,
        "password_hash": hash_password(password),
        "rol": rol,
    }
    result = _col().insert_one(data)
    data["_id"] = str(result.inserted_id)
    del data["password_hash"]
    return data


def obtener_perfil(usuario_id: str) -> dict | None:
    """Devuelve los datos públicos del usuario (sin el hash de la contraseña)."""
    from bson import ObjectId
    try:
        usuario = _col().find_one(
            {"_id": ObjectId(usuario_id)}, {"password_hash": 0}
        )
    except Exception:
        return None
    if not usuario:
        return None
    return {
        "id": str(usuario["_id"]),
        "nombre": usuario["nombre"],
        "correo": usuario["correo"],
        "rol": usuario["rol"],
    }


def actualizar_perfil(usuario_id: str, nombre: str) -> dict | None:
    """Actualiza el nombre del usuario. El correo y el rol no son editables."""
    from bson import ObjectId
    try:
        resultado = _col().update_one(
            {"_id": ObjectId(usuario_id)}, {"$set": {"nombre": nombre}}
        )
    except Exception:
        return None
    if resultado.matched_count == 0:
        return None
    return obtener_perfil(usuario_id)


def cambiar_password(usuario_id: str, password_actual: str, password_nueva: str) -> str | None:
    """Cambia la contraseña verificando primero la actual.

    Devuelve None si todo fue bien, o un mensaje de error describiendo el fallo.
    """
    from bson import ObjectId
    try:
        usuario = _col().find_one({"_id": ObjectId(usuario_id)})
    except Exception:
        return "Usuario inválido"
    if not usuario:
        return "Usuario no encontrado"

    if not verify_password(password_actual, usuario["password_hash"]):
        return "La contraseña actual no es correcta"

    if verify_password(password_nueva, usuario["password_hash"]):
        return "La nueva contraseña debe ser distinta de la actual"

    _col().update_one(
        {"_id": usuario["_id"]},
        {"$set": {"password_hash": hash_password(password_nueva)}},
    )
    return None


def login(correo: str, password: str) -> dict | None:
    usuario = _col().find_one({"correo": correo})
    if not usuario:
        return None
    if not verify_password(password, usuario["password_hash"]):
        return None

    serialize_doc(usuario)
    token = generate_token(usuario)
    return {
        "token": token,
        "usuario": {
            "id": usuario["_id"],
            "nombre": usuario["nombre"],
            "correo": usuario["correo"],
            "rol": usuario["rol"],
        },
    }