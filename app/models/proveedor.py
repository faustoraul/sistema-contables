from datetime import datetime, timezone
from bson import ObjectId
from bson.decimal128 import Decimal128


def make_proveedor_document(
    *,
    nombre: str,
    identificacion: str,
    email: str,
    telefono: str,
    direccion: str,
    user_id: ObjectId,
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "nombre": nombre,
        "identificacion": identificacion,
        "email": email,
        "telefono": telefono,
        "direccion": direccion,
        "saldo_actual": Decimal128("0.00"),
        "activo": True,
        "created_at": now,
        "updated_at": now,
        "created_by": user_id,
    }