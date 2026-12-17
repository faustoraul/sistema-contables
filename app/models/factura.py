from datetime import datetime, timezone
from bson import ObjectId
from bson.decimal128 import Decimal128

def make_factura_document(
    *,
    numero: str,
    cliente_id: ObjectId,
    fecha: datetime,
    lineas: list[dict],
    subtotal,
    descuento_total,
    itbis_total,
    total,
    user_id: ObjectId,
    condicion_pago: str = "contado", # "contado" o "credito"
    observaciones: str = "",
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "numero": numero,
        "cliente_id": cliente_id,
        "fecha": fecha,
        "estado": "borrador",  # borrador | confirmada | anulada
        "condicion_pago": condicion_pago,
        "lineas": lineas,
        "subtotal": subtotal,
        "descuento_total": descuento_total,
        "itbis_total": itbis_total,
        "total": total,
        "observaciones": observaciones,
        # Referencias contables (se llenan al confirmar)
        "asiento_venta_id": None,
        "asiento_costo_id": None,
        "cxc_id": None,
        "created_at": now,
        "created_by": user_id,
        "updated_at": now,
        "confirmed_at": None,
        "confirmed_by": None,
    }