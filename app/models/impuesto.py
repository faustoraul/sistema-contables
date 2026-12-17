"""Estructura del documento de impuesto (ITBIS)."""

from datetime import datetime, timezone


def make_impuesto_document(
    *,
    codigo: str,
    nombre: str,
    tasa: float,
    activo: bool = True,
    vigencia_desde=None,
    vigencia_hasta=None,
    descripcion: str = "",
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "codigo": codigo,
        "nombre": nombre,
        "tasa": tasa,          # fracción Decimal128 (0.1800 = 18 %)
        "activo": activo,
        "vigencia_desde": vigencia_desde or now,
        "vigencia_hasta": vigencia_hasta,
        "descripcion": descripcion,
        "created_at": now,
        "updated_at": now,
    }