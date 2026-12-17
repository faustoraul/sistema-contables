"""Estructura del documento de categoría de producto."""

from datetime import datetime, timezone


def make_categoria_document(*, nombre: str, impuesto_id, activo: bool = True) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "nombre": nombre,
        "impuesto_id": impuesto_id,
        "activo": activo,
        "created_at": now,
        "updated_at": now,
    }