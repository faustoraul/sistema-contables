"""Estructura del documento de cliente."""

from datetime import datetime, timezone
from bson import ObjectId
from bson.decimal128 import Decimal128


def make_cliente_document(
    *,
    nombre: str,
    identificacion: str,
    email: str,
    telefono: str,
    direccion: str,
    limite_credito: Decimal128,
    dias_credito: int,
    user_id: ObjectId,
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "nombre": nombre,
        "identificacion": identificacion,
        "email": email,
        "telefono": telefono,
        "direccion": direccion,
        "limite_credito": limite_credito,
        "dias_credito": dias_credito,
        "saldo_actual": Decimal128("0.00"),
        "activo": True,
        "created_at": now,
        "updated_at": now,
        "created_by": user_id,
    }