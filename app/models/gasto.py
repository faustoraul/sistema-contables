from datetime import datetime, timezone
from bson import ObjectId

def make_gasto_document(
    *, numero, fecha, cuenta_gasto_id, cuenta_gasto_codigo, cuenta_gasto_nombre,
    monto, concepto, medio_pago, user_id
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "numero": numero,
        "fecha": fecha,
        "cuenta_gasto_id": cuenta_gasto_id,
        "cuenta_gasto_codigo": cuenta_gasto_codigo,
        "cuenta_gasto_nombre": cuenta_gasto_nombre,
        "monto": monto,
        "concepto": concepto,
        "medio_pago": medio_pago, # "caja" o "banco"
        "asiento_id": None,
        "created_at": now,
        "created_by": user_id,
    }