import logging
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding

logger = logging.getLogger(__name__)

# Par de claves generado una vez al arrancar el servidor.
# En producción considera persistirlas en disco o en un secret manager.
_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_public_key = _private_key.public_key()


def get_public_key_pem() -> str:
    """Devuelve la clave pública en formato PEM para enviar al frontend."""
    return _public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()


def decrypt(ciphertext_b64: str) -> str:
    """Desencripta un valor cifrado con la clave pública RSA (OAEP + SHA-256)."""
    import base64
    try:
        ciphertext = base64.b64decode(ciphertext_b64)
        plaintext = _private_key.decrypt(
            ciphertext,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        return plaintext.decode()
    except Exception as e:
        logger.warning("Error al desencriptar campo: %s", e)
        raise ValueError("Valor cifrado inválido")