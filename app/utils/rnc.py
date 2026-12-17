"""Validación del RNC dominicano (9 dígitos con dígito verificador módulo 11)."""

import re

_RNC_RE = re.compile(r"^\d{9}$")
_RNC_FORMATEADO_RE = re.compile(r"^\d-\d{2}-\d{5}-\d$")
_PESOS = (7, 9, 8, 6, 5, 4, 3, 2)


class RNCError(ValueError):
    """RNC con formato o dígito verificador inválido."""


def normalize_rnc(value: str) -> str:
    """Elimina guiones y espacios; deja solo los 9 dígitos."""
    if not isinstance(value, str):
        raise RNCError("El RNC debe ser texto")
    digits = re.sub(r"[\s-]", "", value)
    if not _RNC_RE.match(digits):
        raise RNCError("El RNC debe contener 9 dígitos")
    return digits


def compute_check_digit(digits8: str) -> int:
    """Calcula el dígito verificador módulo 11 según la DGII."""
    if len(digits8) != 8 or not digits8.isdigit():
        raise RNCError("Se esperaban 8 dígitos")
    suma = sum(int(d) * p for d, p in zip(digits8, _PESOS))
    residuo = suma % 11
    verificador = (11 - residuo) % 11
    if verificador == 10:
        verificador = 1
    elif verificador == 11:
        verificador = 2
    return verificador


def validate_rnc(value: str) -> str:
    """Devuelve el RNC normalizado (9 dígitos). Lanza RNCError si no es válido."""
    digits = normalize_rnc(value)
    # La DGII nunca asigna RNC con todos los dígitos iguales.
    # Este chequeo descarta 000000000, 111111111, etc., que pasarían
    # la aritmética módulo 11 pero no son RNC reales.
    if len(set(digits)) == 1:
        raise RNCError("El RNC no puede tener todos los dígitos iguales")
    esperado = compute_check_digit(digits[:8])
    if int(digits[8]) != esperado:
        raise RNCError("Dígito verificador del RNC incorrecto")
    return digits


def format_rnc(digits: str) -> str:
    """Formatea como X-XX-XXXXX-X."""
    d = normalize_rnc(digits)
    return f"{d[0]}-{d[1:3]}-{d[3:8]}-{d[8]}"