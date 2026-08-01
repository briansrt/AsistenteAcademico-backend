import logging
from flask import Blueprint, request, jsonify
from services import auth_service
from services.crypto_service import get_public_key_pem, decrypt
from utils.validators import validate_json, validate_email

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