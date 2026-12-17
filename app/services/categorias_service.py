from datetime import datetime, timezone
from bson import ObjectId
from app.models.categoria import make_categoria_document

class CategoriaServiceError(Exception):
    pass

def _oid(v): return v if isinstance(v, ObjectId) else ObjectId(str(v))

def listar_categorias(db):
    return list(db.categorias_producto.find({"activo": True}).sort("nombre", 1))

def get_categoria(db, id_):
    try: return db.categorias_producto.find_one({"_id": _oid(id_)})
    except: return None

def create_categoria(db, *, nombre, impuesto_id, user_id=None):
    nombre = (nombre or "").strip()
    if not nombre:
        raise CategoriaServiceError("El nombre de la categoría es obligatorio")
    if db.categorias_producto.find_one({"nombre": nombre}):
        raise CategoriaServiceError(f"Ya existe la categoría {nombre}")
    
    doc = make_categoria_document(nombre=nombre, impuesto_id=_oid(impuesto_id))
    return db.categorias_producto.insert_one(doc).inserted_id

def update_categoria(db, id_, *, nombre, impuesto_id):
    doc = get_categoria(db, id_)
    if not doc:
        raise CategoriaServiceError("Categoría no encontrada")
    nombre = (nombre or "").strip()
    if db.categorias_producto.find_one({"nombre": nombre, "_id": {"$ne": doc["_id"]}}):
        raise CategoriaServiceError(f"Ya existe otra categoría con el nombre {nombre}")
    
    db.categorias_producto.update_one(
        {"_id": doc["_id"]},
        {"$set": {"nombre": nombre, "impuesto_id": _oid(impuesto_id), "updated_at": datetime.now(timezone.utc)}}
    )