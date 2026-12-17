from datetime import datetime, timezone
from app.utils.money import to_decimal128

def make_producto_document(
    *,
    sku: str,
    nombre: str,
    categoria_id,
    precio_venta,
    existencia_inicial,
    costo_inicial,
    minimo,
    codigo_barras: str = "",
    user_id=None,
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "sku": sku.strip().upper(),
        "nombre": nombre.strip(),
        "categoria_id": categoria_id,
        "precio_venta": to_decimal128(precio_venta),
        "existencia": to_decimal128(existencia_inicial),
        "costo_actual": to_decimal128(costo_inicial),
        "minimo": to_decimal128(minimo),
        "codigo_barras": codigo_barras.strip(),
        "activo": True,
        "created_at": now,
        "updated_at": now,
        "created_by": user_id,
    }