# CLAUDE.md

## Proyecto

**Asistente Virtual Universitario con IA**

Backend desarrollado en **Python + Flask** que permite a un asistente virtual responder preguntas relacionadas con información académica de una universidad utilizando Claude en AWS Bedrock y una base de datos MongoDB Atlas.

---

# Objetivo

Construir una API REST que sirva como intermediario entre el frontend, la base de datos y el modelo de IA.

El asistente debe responder preguntas como:

* ¿El profesor de Redes hoy tiene clase?
* ¿Qué auditorios tienen videobeam?
* ¿Cuáles son los horarios de Ingeniería de Sistemas?
* ¿Cómo hago una matrícula?
* ¿Dónde queda Bienestar Universitario?

Siempre debe priorizar la información almacenada en la base de datos antes de generar una respuesta con IA.

---

# Stack Tecnológico

* Python 3.12+
* Flask
* MongoDB Atlas (PyMongo)
* Claude en AWS Bedrock (`anthropic[bedrock]`)
* PyJWT + bcrypt (autenticación)
* Flasgger (Swagger UI)
* python-dotenv

---

# Arquitectura

```
backend/
│
├── app.py
├── config.py
├── swagger.yml
├── .env
│
├── routes/
│   ├── auth.py
│   ├── chat.py
│   ├── horarios.py
│   ├── docentes.py
│   ├── auditorios.py
│   └── materias.py
│
├── services/
│   ├── ai_service.py
│   ├── mongo_service.py
│   ├── auth_service.py
│   ├── sesiones_service.py
│   ├── memoria_service.py
│   ├── horarios_service.py
│   ├── docentes_service.py
│   ├── auditorios_service.py
│   └── materias_service.py
│
├── models/
│   ├── usuario.py
│   ├── horario.py
│   ├── docente.py
│   ├── auditorio.py
│   ├── materia.py
│   ├── sesion.py
│   └── memoria.py
│
├── database/
│   └── connection.py
│
├── utils/
│   ├── prompts.py
│   ├── validators.py
│   └── auth_middleware.py
│
└── tests/
```

---

# Responsabilidades

## Routes

Las rutas solo reciben peticiones HTTP y aplican decoradores de autenticación.
No deben contener lógica de negocio.

## Services

Toda la lógica debe implementarse aquí. Los servicios:

* consultan MongoDB
* procesan datos
* llaman a Claude cuando sea necesario
* gestionan sesiones y memoria

## Models

Representan la estructura de los documentos almacenados en MongoDB.

## Database

Únicamente contiene la conexión con MongoDB.

## Utils

* `prompts.py` — construye el system prompt para Claude incluyendo contexto y memoria
* `validators.py` — decorador `@validate_json` y validación de email
* `auth_middleware.py` — decoradores `@require_token` y `@require_admin`

---

# Base de datos — Colecciones

## usuarios
```json
{
  "nombre": "",
  "correo": "",
  "password_hash": "",
  "rol": "admin | usuario"
}
```

## docentes
```json
{
  "nombre": "",
  "correo": "",
  "departamento": ""
}
```

## materias
```json
{
  "nombre": "",
  "codigo": "",
  "programa": ""
}
```

## horarios
Referencias a `docentes` y `materias` por ObjectId.
```json
{
  "docente_id": "ObjectId",
  "materia_id": "ObjectId",
  "dia": "",
  "hora_inicio": "",
  "hora_fin": "",
  "aula": ""
}
```

## auditorios
```json
{
  "nombre": "",
  "capacidad": 40,
  "videobeam": true,
  "aire": true
}
```

## sesiones (memoria corta)
Se crea automáticamente al chatear. Expira tras 30 min de inactividad.
```json
{
  "usuario_id": "",
  "mensajes": [{ "rol": "user|assistant", "contenido": "", "timestamp": "" }],
  "creada_en": "",
  "actualizada_en": ""
}
```

## memorias (memoria larga)
Resumen generado por Claude de las conversaciones del usuario. Persiste entre sesiones.
```json
{
  "usuario_id": "",
  "contenido": "",
  "creada_en": "",
  "actualizada_en": ""
}
```

---

# API — Endpoints

## Autenticación

| Método | Ruta | Acceso | Descripción |
|--------|------|--------|-------------|
| POST | `/auth/register` | Público | Registrar usuario (rol: admin \| usuario) |
| POST | `/auth/login` | Público | Login → devuelve JWT |

## Chat

| Método | Ruta | Acceso | Descripción |
|--------|------|--------|-------------|
| POST | `/chat/` | Token | Consultar al asistente IA |
| GET | `/chat/memoria` | Token | Ver memoria larga del usuario |
| DELETE | `/chat/memoria` | Token | Borrar memoria larga |
| DELETE | `/chat/sesion` | Token | Cerrar sesión activa (reinicia memoria corta) |

## Docentes

| Método | Ruta | Acceso |
|--------|------|--------|
| GET | `/docentes/` | Público |
| GET | `/docentes/<id>` | Público |
| GET | `/docentes/<id>/horarios` | Público |
| POST | `/docentes/` | Admin |
| PUT | `/docentes/<id>` | Admin |
| DELETE | `/docentes/<id>` | Admin |

## Horarios

| Método | Ruta | Acceso |
|--------|------|--------|
| GET | `/horarios/` | Público |
| GET | `/horarios/<id>` | Público |
| POST | `/horarios/` | Admin |
| PUT | `/horarios/<id>` | Admin |
| DELETE | `/horarios/<id>` | Admin |

Los horarios devuelven los datos completos de docente y materia (populados).
Filtros: `?dia=lunes`, `?materia_id=<id>`.

## Auditorios

| Método | Ruta | Acceso |
|--------|------|--------|
| GET | `/auditorios/` | Público |
| GET | `/auditorios/<id>` | Público |
| POST | `/auditorios/` | Admin |
| PUT | `/auditorios/<id>` | Admin |
| DELETE | `/auditorios/<id>` | Admin |

Filtros: `?videobeam=true`, `?aire=true`.

## Materias

| Método | Ruta | Acceso |
|--------|------|--------|
| GET | `/materias/` | Público |
| GET | `/materias/<id>` | Público |
| POST | `/materias/` | Admin |
| PUT | `/materias/<id>` | Admin |
| DELETE | `/materias/<id>` | Admin |

Filtros: `?programa=Sistemas`.

---

# Autenticación JWT

* Token expira en 24 horas
* Header requerido: `Authorization: Bearer <token>`
* Roles: `admin` (CRUD completo) y `usuario` (solo lectura + chat)
* Contraseñas hasheadas con bcrypt

---

# Sistema de Memoria

## Memoria corta (sesión)
* Se activa automáticamente al chatear
* Guarda hasta 20 mensajes por sesión en MongoDB
* Expira tras 30 minutos de inactividad
* Se reinicia con `DELETE /chat/sesion`

## Memoria larga (resumen persistente)
* Claude genera un resumen tras 4+ mensajes en una sesión
* Se actualiza al final de cada turno de chat
* Persiste entre sesiones para personalizar respuestas
* Visible y borrable por el usuario

---

# Claude en AWS Bedrock

Modelo: `us.anthropic.claude-haiku-4-5-20251001-v1:0`

Claude se usa para:
* Responder preguntas del asistente con contexto de la BD
* Generar resúmenes de memoria larga

No usar Claude para consultas simples que puedan resolverse directamente con MongoDB.

---

# Variables de entorno

```
MONGO_URI=
DATABASE_NAME=universidad
FLASK_ENV=development

AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_REGION=us-east-1

JWT_SECRET=
```

Nunca escribir credenciales en el código. Siempre leer desde `.env`.

---

# Convenciones de código

* Seguir PEP 8
* Utilizar type hints cuando sea posible
* Funciones pequeñas con una sola responsabilidad
* Evitar duplicación de código
* Nombres descriptivos en español o inglés de forma consistente
* Sin lógica de negocio en las rutas

---

# Manejo de errores

Todas las rutas devuelven JSON. Códigos HTTP usados:

* 200 OK
* 201 Created
* 400 Bad Request
* 401 Unauthorized
* 403 Forbidden
* 404 Not Found
* 409 Conflict
* 500 Internal Server Error
* 503 Service Unavailable (MongoDB caído)

---

# Swagger UI

Disponible en `http://127.0.0.1:5000/apidocs/`

Para probar endpoints protegidos: usar el botón **Authorize** e ingresar `Bearer <token>`.