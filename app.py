import os
from flask import Flask, jsonify
from dotenv import load_dotenv
from pymongo.errors import PyMongoError
from flasgger import Swagger
from routes.auth import auth_bp
from routes.chat import chat_bp
from routes.docentes import docentes_bp
from routes.horarios import horarios_bp
from routes.auditorios import auditorios_bp
from routes.materias import materias_bp

load_dotenv()


def create_app(config_name: str = "development") -> Flask:
    app = Flask(__name__)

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