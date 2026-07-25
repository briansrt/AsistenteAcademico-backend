import re
from functools import wraps
from flask import request, jsonify


def validate_json(*required_fields):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not request.is_json:
                return jsonify({"error": "El cuerpo debe ser JSON"}), 400
            data = request.get_json()
            missing = [field for field in required_fields if data.get(field) is None]
            if missing:
                return jsonify({"error": f"Campos requeridos: {', '.join(missing)}"}), 400
            return f(*args, **kwargs)
        return decorated
    return decorator


def validate_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None