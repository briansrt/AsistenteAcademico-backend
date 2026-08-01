import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from pymongo.errors import PyMongoError
from flasgger import Swagger
from routes.auth import auth_bp
from routes.chat import chat_bp
from routes.docentes import docentes_bp
from routes.horarios import horarios_bp
from routes.auditorios import auditorios_bp
from routes.materias import materias_bp
from routes.admin import admin_bp
from routes.conversaciones import conversaciones_bp

load_dotenv()


def create_app(config_name: str = "development") -> Flask:
    app = Flask(__name__)

    # CORS: permite que el frontend (Angular) consuma la API desde otro origen.
    # En desarrollo se acepta cualquier puerto de localhost/127.0.0.1 (Angular
    # puede arrancar en un puerto distinto a 4200). En producción, define los
    # orígenes exactos en la variable de entorno CORS_ORIGINS (separados por comas).
    cors_origins = os.getenv("CORS_ORIGINS")
    if cors_origins:
        origins = [o.strip() for o in cors_origins.split(",")]
    else:
        origins = [r"http://localhost:\d+", r"http://127\.0\.0\.1:\d+"]
    CORS(app, resources={r"/*": {"origins": origins}})

    if config_name == "production":
        from config import ProductionConfig
        app.config.from_object(ProductionConfig)
    elif config_name == "testing":
        from config import TestingConfig
        app.config.from_object(TestingConfig)
    else:
        from config import DevelopmentConfig
        app.config.from_object(DevelopmentConfig)

    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": "apispec",
                "route": "/apispec.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/apidocs/",
        "auth": {},
    }
    Swagger(app, template_file="swagger.yml", config=swagger_config)

    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(docentes_bp)
    app.register_blueprint(horarios_bp)
    app.register_blueprint(auditorios_bp)
    app.register_blueprint(materias_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(conversaciones_bp)

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"error": "Solicitud inválida", "detalle": str(error)}), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Recurso no encontrado"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"error": "Error interno del servidor"}), 500

    @app.errorhandler(PyMongoError)
    def mongo_error(error):
        return jsonify({"error": "Error de conexión con la base de datos"}), 503

    return app


if __name__ == "__main__":
    env = os.getenv("FLASK_ENV", "development")
    app = create_app(config_name=env)
    app.run(debug=app.config.get("DEBUG", True))