import logging
from flask import Blueprint, request, jsonify
from services import auth_service
from utils.validators import validate_json, validate_email

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
logger = logging.getLogger(__name__)


@auth_bp.post("/register")
@validate_json("nombre", "correo", "password")
def register():
    body = request.get_json()

    if not validate_email(body["correo"]):
        return jsonify({"error": "Formato de correo inválido"}), 400

    if len(body["password"]) < 6:
        return jsonify({"error": "La contraseña debe tener al menos 6 caracteres"}), 400

    rol = body.get("rol", "usuario")
    if rol not in ("admin", "usuario"):
        return jsonify({"error": "Rol inválido. Usa 'admin' o 'usuario'"}), 400

    usuario = auth_service.register(
        nombre=body["nombre"],
        correo=body["correo"],
        password=body["password"],
        rol=rol,
    )
    if not usuario:
        return jsonify({"error": "El correo ya está registrado"}), 409

    return jsonify(usuario), 201


@auth_bp.post("/login")
@validate_json("correo", "password")
def login():
    body = request.get_json()

    resultado = auth_service.login(
        correo=body["correo"],
        password=body["password"],
    )
    if not resultado:
        return jsonify({"error": "Correo o contraseña incorrectos"}), 401

    return jsonify(resultado), 200