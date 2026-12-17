"""Utilidades contables compartidas."""

from datetime import datetime
from decimal import Decimal
from typing import Optional


def parse_iso_date(value: Optional[str]) -> Optional[datetime]:
    """Acepta 'YYYY-MM-DD' o datetime ya parseado."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError as exc:
        raise ValueError(f"Fecha inválida: {value!r}") from exc


def delta_natural(debe: Decimal, haber: Decimal, naturaleza: str) -> Decimal:
    """Variación del saldo en signo natural.

    Deudora: +debe -haber (positivo = saldo deudor = normal)
    Acreedora: +haber -debe (positivo = saldo acreedor = normal)
    """
    if naturaleza == "deudora":
        return debe - haber
    return haber - debe