from datetime import datetime, timezone
from bson import ObjectId
from app.models.producto import make_producto_document
from app.utils.money import quantize_2, to_decimal

class ProductoServiceError(Exception):
    pass

def _oid(v): return v if isinstance(v, ObjectId) else ObjectId(str(v))

def listar_productos(db, *, q=None, estado="activos"):
    filtro = {}
    if estado == "activos": filtro["activo"] = True
    elif estado == "inactivos": filtro["activo"] = False
    if q:
        filtro["$or"] = [
            {"nombre": {"$regex": q, "$options": "i"}},
            {"sku": {"$regex": q, "$options": "i"}},
            {"codigo_barras": {"$regex": q, "$options": "i"}}
        ]
    return list(db.productos.find(filtro).sort("nombre", 1))

def get_producto(db, id_):
    try: return db.productos.find_one({"_id": _oid(id_)})
    except: return None

def create_producto(db, *, sku, nombre, categoria_id, precio_venta, existencia, costo, minimo, codigo_barras="", user_id=None):
    sku = (sku or "").strip().upper()
    if not sku: raise ProductoServiceError("El SKU es obligatorio")
    if db.productos.find_one({"sku": sku}): raise ProductoServiceError(f"El SKU {sku} ya existe")
    
    try:
        precio = quantize_2(precio_venta)
        exist = quantize_2(existencia)
        costo_d = quantize_2(costo)
        minimo_d = quantize_2(minimo)
        if exist < 0 or precio < 0 or costo_d < 0:
            raise ValueError
    except ValueError:
        raise ProductoServiceError("Los valores numéricos deben ser válidos y positivos")

    doc = make_producto_document(
        sku=sku, nombre=nombre, categoria_id=_oid(categoria_id),
        precio_venta=precio, existencia_inicial=exist, costo_inicial=costo_d,
        minimo=minimo_d, codigo_barras=codigo_barras, user_id=_oid(user_id) if user_id else None
    )
    return db.productos.insert_one(doc).inserted_id

def toggle_producto(db, id_):
    doc = get_producto(db, id_)
    if not doc: raise ProductoServiceError("Producto no encontrado")
    nuevo = not doc.get("activo", True)
    db.productos.update_one({"_id": doc["_id"]}, {"$set": {"activo": nuevo, "updated_at": datetime.now(timezone.utc)}})
    return nuevo