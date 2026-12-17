"""Estructura del documento de período contable (mensual)."""

from datetime import datetime, timezone

ESTADOS_PERIODO = ("abierto", "cerrado", "bloqueado")


def make_periodo_document(anio: int, mes: int) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "anio": anio,
        "mes": mes,
        "estado": "abierto",
        "opened_at": now,
        "closed_at": None,
        "closed_by": None,
        "reopened_at": None,
        "notes": "",
    }