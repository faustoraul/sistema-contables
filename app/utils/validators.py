"""Validadores de entrada para usuarios y roles."""

import re

USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,39}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LEN = 10


def normalize_username(value: str) -> str:
    return (value or "").strip().lower()


def normalize_email(value: str) -> str:
    return (value or "").strip().lower()


def validate_username(username: str) -> None:
    if not isinstance(username, str) or not USERNAME_RE.match(username):
        raise ValueError(
            "El usuario debe tener entre 3 y 40 caracteres, comenzar con letra "
            "o número y usar solo minúsculas, dígitos, '.', '-' o '_'"
        )


def validate_email(email: str) -> None:
    if not isinstance(email, str) or not EMAIL_RE.match(email):
        raise ValueError("Correo electrónico inválido")


def validate_password(password: str) -> None:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LEN:
        raise ValueError(
            f"La contraseña debe tener al menos {MIN_PASSWORD_LEN} caracteres"
        )


def validate_full_name(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("El nombre completo es obligatorio")