from datetime import datetime, timezone, timedelta
from bson import ObjectId
from app.utils.money import to_decimal128

def crear_cuenta_por_pagar(db, *, proveedor_id, compra_id, monto, dias_credito=30, session=None):
    now = datetime.now(timezone.utc)
    vencimiento = now + timedelta(days=dias_credito)
    
    doc_cxp = {
        "proveedor_id": proveedor_id,
        "compra_id": compra_id,
        "fecha_emision": now,
        "fecha_vencimiento": vencimiento,
        "monto_original": to_decimal128(monto),
        "saldo_pendiente": to_decimal128(monto),
        "estado": "pendiente",
        "created_at": now
    }
    res = db.cuentas_por_pagar.insert_one(doc_cxp, session=session)
    
    # Aumentar el saldo del proveedor
    db.proveedores.update_one(
        {"_id": proveedor_id},
        {"$inc": {"saldo_actual": to_decimal128(monto)}},
        session=session
    )
    return res.inserted_id