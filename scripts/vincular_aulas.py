"""Vincula los horarios existentes con la colección de auditorios.

Los horarios creados antes de relacionar el aula con los espacios solo tienen
el nombre en texto libre. Este script los empareja por nombre (ignorando
mayúsculas y espacios) y les asigna el auditorio_id correspondiente.

Uso:
    python -m scripts.vincular_aulas           # muestra qué haría, sin escribir
    python -m scripts.vincular_aulas --aplicar # guarda los cambios
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import get_db  # noqa: E402


def _normalizar(nombre: str) -> str:
    return (nombre or "").strip().lower()


def main(aplicar: bool) -> None:
    db = get_db()

    espacios = {_normalizar(a["nombre"]): a for a in db["auditorios"].find()}
    if not espacios:
        print("No hay auditorios registrados. Crea los espacios antes de vincular.")
        return

    print(f"Espacios disponibles: {', '.join(a['nombre'] for a in espacios.values())}\n")

    horarios = list(db["horarios"].find({"auditorio_id": {"$in": [None, ""]}}))
    if not horarios:
        print("Todos los horarios ya están vinculados. Nada que hacer.")
        return

    vinculados, sin_coincidencia = 0, []

    for h in horarios:
        aula = h.get("aula", "")
        espacio = espacios.get(_normalizar(aula))

        if not espacio:
            sin_coincidencia.append(aula or "(vacío)")
            continue

        print(f"  {aula!r} -> {espacio['nombre']} ({espacio['_id']})")
        if aplicar:
            db["horarios"].update_one(
                {"_id": h["_id"]},
                {"$set": {"auditorio_id": str(espacio["_id"]), "aula": espacio["nombre"]}},
            )
        vinculados += 1

    print()
    if aplicar:
        print(f"{vinculados} horario(s) vinculado(s).")
    else:
        print(f"{vinculados} horario(s) se vincularían. Usa --aplicar para guardar.")

    if sin_coincidencia:
        print(
            f"\nSin coincidencia ({len(sin_coincidencia)}): {', '.join(sin_coincidencia)}"
        )
        print("Crea esos espacios en Auditorios o edita el horario a mano.")


if __name__ == "__main__":
    main(aplicar="--aplicar" in sys.argv)
