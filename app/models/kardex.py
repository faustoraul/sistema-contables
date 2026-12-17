from datetime import datetime, timezone

def make_kardex_document(
    *,
    producto_id,
    tipo: str,
    referencia: str,
    cantidad,
    costo_unitario,
    costo_total,
    existencia_saldo,
    costo_promedio_saldo,
    user_id,
) -> dict:
    return {
        "producto_id": producto_id,
        "fecha": datetime.now(timezone.utc),
        "tipo": tipo,
        "referencia": referencia,
        "cantidad": cantidad,
        "costo_unitario": costo_unitario,
        "costo_total": costo_total,
        "existencia_saldo": existencia_saldo,
        "costo_promedio_saldo": costo_promedio_saldo,
        "created_by": user_id,
    }