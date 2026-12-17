from datetime import datetime, timezone
from bson import ObjectId

def make_compra_document(
    *, numero, proveedor_id, fecha, lineas, subtotal, itbis_total, total,
    condicion_pago, user_id, observaciones=""
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "numero": numero,
        "proveedor_id": proveedor_id,
        "fecha": fecha,
        "estado": "borrador",
        "condicion_pago": condicion_pago,
        "lineas": lineas,
        "subtotal": subtotal,
        "itbis_total": itbis_total,
        "total": total,
        "observaciones": observaciones,
        "asiento_compra_id": None,
        "cxp_id": None,
        "created_at": now,
        "created_by": user_id,
        "updated_at": now,
        "confirmed_at": None,
        "confirmed_by": None,
    }