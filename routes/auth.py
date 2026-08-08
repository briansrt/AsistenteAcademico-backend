import logging
from flask import Blueprint, request, jsonify, g
from services import auth_service
from services.crypto_service import get_public_key_pem, decrypt
from utils.validators import validate_json, validate_email
from utils.auth_middleware import require_token

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
logger = logging.getLogger(__name__)


@auth_bp.get("/public-key")
def public_key():
    """Devuelve la clave pública RSA para que el frontend encripte las credenciales."""
    return jsonify({"public_key": get_public_key_pem()}), 200


def _desencriptar_campo(valor: str, nombre: str) -> str | None:
    """Intenta desencriptar un campo. Devuelve None si falla."""
    try:
        return decrypt(valor)
    except ValueError:
        logger.warning("Campo '%s' no pudo desencriptarse", nombre)
        return None


@auth_bp.post("/register")
@validate_json("nombre", "correo", "password")
def register():
    body = request.get_json()

    correo = _desencriptar_campo(body["correo"], "correo")
    password = _desencriptar_campo(body["password"], "password")

    if correo is None or password is None:
        return jsonify({"error": "Credenciales cifradas inválidas"}), 400

    if not validate_email(correo):
        return jsonify({"error": "Formato de correo inválido"}), 400

    if len(password) < 6:
        return jsonify({"error": "La contraseña debe tener al menos 6 caracteres"}), 400

    rol = body.get("rol", "usuario")
    if rol not in ("admin", "usuario"):
        return jsonify({"error": "Rol inválido. Usa 'admin' o 'usuario'"}), 400

    usuario = auth_service.register(
        nombre=body["nombre"],
        correo=correo,
        password=password,
        rol=rol,
    )
    if not usuario:
        return jsonify({"error": "El correo ya está registrado"}), 409

    return jsonify(usuario), 201


@auth_bp.post("/login")
@validate_json("correo", "password")
def login():
    body = request.get_json()

    correo = _desencriptar_campo(body["correo"], "correo")
    password = _desencriptar_campo(body["password"], "password")

    if correo is None or password is None:
        return jsonify({"error": "Credenciales cifradas inválidas"}), 400

    resultado = auth_service.login(correo=correo, password=password)
    if not resultado:
        return jsonify({"error": "Correo o contraseña incorrectos"}), 401

    return jsonify(resultado), 200


@auth_bp.get("/perfil")
@require_token
def obtener_perfil():
    """Devuelve el perfil del usuario autenticado."""
    perfil = auth_service.obtener_perfil(g.usuario["sub"])
    if not perfil:
        return jsonify({"error": "Usuario no encontrado"}), 404
    return jsonify(perfil), 200


@auth_bp.put("/perfil")
@require_token
@validate_json("nombre")
def actualizar_perfil():
    """Actualiza el nombre del usuario autenticado."""
    nombre = (request.get_json()["nombre"] or "").strip()
    if len(nombre) < 3:
        return jsonify({"error": "El nombre debe tener al menos 3 caracteres"}), 400

    perfil = auth_service.actualizar_perfil(g.usuario["sub"], nombre)
    if not perfil:
        return jsonify({"error": "Usuario no encontrado"}), 404
    return jsonify(perfil), 200


@auth_bp.put("/password")
@require_token
@validate_json("password_actual", "password_nueva")
def cambiar_password():
    """Cambia la contraseña del usuario. Ambos campos llegan cifrados con RSA."""
    body = request.get_json()

    actual = _desencriptar_campo(body["password_actual"], "password_actual")
    nueva = _desencriptar_campo(body["password_nueva"], "password_nueva")

    if actual is None or nueva is None:
        return jsonify({"error": "Credenciales cifradas inválidas"}), 400

    if len(nueva) < 6:
        return jsonify({"error": "La contraseña debe tener al menos 6 caracteres"}), 400

    error = auth_service.cambiar_password(g.usuario["sub"], actual, nueva)
    if error:
        return jsonify({"error": error}), 400

    return jsonify({"message": "Contraseña actualizada correctamente"}), 200