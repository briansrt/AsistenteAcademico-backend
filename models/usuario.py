from dataclasses import dataclass
from typing import Literal


@dataclass
class Usuario:
    nombre: str
    correo: str
    password_hash: str
    rol: Literal["admin", "usuario"]

    def to_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "correo": self.correo,
            "password_hash": self.password_hash,
            "rol": self.rol,
        }

    def to_public_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "correo": self.correo,
            "rol": self.rol,
        }

    @staticmethod
    def from_dict(data: dict) -> "Usuario":
        return Usuario(
            nombre=data.get("nombre", ""),
            correo=data.get("correo", ""),
            password_hash=data.get("password_hash", ""),
            rol=data.get("rol", "usuario"),
        )