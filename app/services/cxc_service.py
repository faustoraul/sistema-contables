from bson import ObjectId
from datetime import datetime, timezone, timedelta
from bson.decimal128 import Decimal128
from app.utils.money import to_decimal128

class CxCError(Exception):
    pass

def crear_cuenta_por_cobrar(db, *, cliente_id, factura_id, monto, dias_credito=30, session=None):
    """Crea un documento en cuentas_por_cobrar y actualiza el saldo del cliente."""
    now = datetime.now(timezone.utc)
    vencimiento = now + timedelta(days=dias_credito)
    
    doc_cxc = {
        "cliente_id": cliente_id,
        "factura_id": factura_id,
        "fecha_emision": now,
        "fecha_vencimiento": vencimiento,
        "monto_original": to_decimal128(monto),
        "saldo_pendiente": to_decimal128(monto),
        "estado": "pendiente",
        "created_at": now
    }
    
    res = db.cuentas_por_cobrar.insert_one(doc_cxc, session=session)
    cxc_id = res.inserted_id
    
    # Actualizar el saldo del cliente
    db.clientes.update_one(
        {"_id": cliente_id},
        {"$inc": {"saldo_actual": to_decimal128(monto)}}
    )
    
    return cxc_id