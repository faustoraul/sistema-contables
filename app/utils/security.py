"""Hash y verificación de contraseñas con Werkzeug (scrypt)."""

from werkzeug.security import generate_password_hash, check_password_hash


def hash_password(plain: str) -> str:
    """Devuelve el hash scrypt de la contraseña."""
    return generate_password_hash(plain, method="scrypt")


def verify_password(plain: str, hashed: str) -> bool:
    """Compara contraseña con hash. Falla silenciosamente si el hash es inválido."""
    if not hashed:
        return False
    try:
        return check_password_hash(hashed, plain)
    except Exception:
        return False