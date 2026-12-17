"""Utilidades para trabajar con fechas UTC de forma consistente."""

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Devuelve el instante actual como datetime aware en UTC."""
    return datetime.now(timezone.utc)


def ensure_utc(dt):
    """Devuelve dt como datetime aware en UTC.

    - None → None
    - naive → se asume UTC (que es como PyMongo lo persiste)
    - aware → se convierte a UTC
    """
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
