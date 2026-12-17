from datetime import datetime, timezone
from bson import ObjectId
from app.models.proveedor import make_proveedor_document


class ProveedorServiceError(Exception):
    pass


def _oid(value) -> ObjectId:
    return value if isinstance(value, ObjectId) else ObjectId(str(value))


def listar_proveedores(db, *, q: str | None = None, estado: str = "todas"):
    filtro: dict = {}
    if estado == "activos":
        filtro["activo"] = True
    elif estado == "inactivos":
        filtro["activo"] = False

    if q:
        q = q.strip()
        if q:
            filtro["$or"] = [
                {"nombre": {"$regex": q, "$options": "i"}},
                {"identificacion": {"$regex": q, "$options": "i"}},
            ]
    return list(db.proveedores.find(filtro).sort("nombre", 1))


def get_proveedor_by_id(db, id_):
    try:
        return db.proveedores.find_one({"_id": _oid(id_)})
    except Exception:
        return None


def create_proveedor(db, *, nombre: str, identificacion: str = "", email: str = "", telefono: str = "", direccion: str = "", user_id: str):
    nombre = (nombre or "").strip()
    if not nombre:
        raise ProveedorServiceError("El nombre del proveedor es obligatorio")

    identificacion = (identificacion or "").strip()
    if identificacion:
        if db.proveedores.find_one({"identificacion": identificacion}) is not None:
            raise ProveedorServiceError(f"Ya existe un proveedor con la identificación {identificacion}")

    doc = make_proveedor_document(
        nombre=nombre, identificacion=identificacion, email=(email or "").strip().lower(),
        telefono=(telefono or "").strip(), direccion=(direccion or "").strip(), user_id=_oid(user_id)
    )
    return db.proveedores.insert_one(doc).inserted_id


def update_proveedor(db, id_, *, nombre: str, identificacion: str = "", email: str = "", telefono: str = "", direccion: str = ""):
    doc = get_proveedor_by_id(db, id_)
    if doc is None:
        raise ProveedorServiceError("Proveedor no encontrado")

    nombre = (nombre or "").strip()
    if not nombre:
        raise ProveedorServiceError("El nombre del proveedor es obligatorio")

    identificacion = (identificacion or "").strip()
    if identificacion:
        existente = db.proveedores.find_one({"identificacion": identificacion})
        if existente and existente["_id"] != doc["_id"]:
            raise ProveedorServiceError(f"Ya existe otro proveedor con la identificación {identificacion}")

    db.proveedores.update_one(
        {"_id": doc["_id"]},
        {
            "$set": {
                "nombre": nombre, "identificacion": identificacion,
                "email": (email or "").strip().lower(), "telefono": (telefono or "").strip(),
                "direccion": (direccion or "").strip(), "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    return doc["_id"]


def toggle_proveedor(db, id_) -> bool:
    doc = get_proveedor_by_id(db, id_)
    if doc is None:
        raise ProveedorServiceError("Proveedor no encontrado")

    nuevo_estado = not bool(doc.get("activo", True))
    db.proveedores.update_one(
        {"_id": doc["_id"]},
        {"$set": {"activo": nuevo_estado, "updated_at": datetime.now(timezone.utc)}},
    )
    return nuevo_estado