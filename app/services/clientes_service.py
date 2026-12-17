"""Servicios de gestión de clientes y crédito."""

import re
from datetime import datetime, timezone

from bson import ObjectId

from app.models.cliente import make_cliente_document
from app.utils.money import quantize_2, to_decimal128


class ClienteServiceError(Exception):
    """Error de negocio en operaciones con clientes."""


def _oid(value) -> ObjectId:
    return value if isinstance(value, ObjectId) else ObjectId(str(value))


def listar_clientes(db, *, q: str | None = None, estado: str = "todas"):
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
    return list(db.clientes.find(filtro).sort("nombre", 1))


def get_cliente_by_id(db, id_):
    try:
        return db.clientes.find_one({"_id": _oid(id_)})
    except Exception:
        return None


def create_cliente(
    db,
    *,
    nombre: str,
    identificacion: str = "",
    email: str = "",
    telefono: str = "",
    direccion: str = "",
    limite_credito: any = "0",
    dias_credito: int = 0,
    user_id: str,
):
    nombre = (nombre or "").strip()
    if not nombre:
        raise ClienteServiceError("El nombre del cliente es obligatorio")

    identificacion = (identificacion or "").strip()
    if identificacion:
        if db.clientes.find_one({"identificacion": identificacion}) is not None:
            raise ClienteServiceError(f"Ya existe un cliente con la identificación {identificacion}")

    try:
        limite = quantize_2(limite_credito)
        if limite < 0:
            raise ValueError
    except Exception:
        raise ClienteServiceError("El límite de crédito no puede ser negativo")

    if dias_credito < 0:
        raise ClienteServiceError("Los días de crédito no pueden ser negativos")

    doc = make_cliente_document(
        nombre=nombre,
        identificacion=identificacion,
        email=(email or "").strip().lower(),
        telefono=(telefono or "").strip(),
        direccion=(direccion or "").strip(),
        limite_credito=to_decimal128(limite),
        dias_credito=dias_credito,
        user_id=_oid(user_id),
    )
    return db.clientes.insert_one(doc).inserted_id


def update_cliente(
    db,
    id_,
    *,
    nombre: str,
    identificacion: str = "",
    email: str = "",
    telefono: str = "",
    direccion: str = "",
    limite_credito: any = "0",
    dias_credito: int = 0,
):
    doc = get_cliente_by_id(db, id_)
    if doc is None:
        raise ClienteServiceError("Cliente no encontrado")

    nombre = (nombre or "").strip()
    if not nombre:
        raise ClienteServiceError("El nombre del cliente es obligatorio")

    identificacion = (identificacion or "").strip()
    if identificacion:
        existente = db.clientes.find_one({"identificacion": identificacion})
        if existente and existente["_id"] != doc["_id"]:
            raise ClienteServiceError(f"Ya existe otro cliente con la identificación {identificacion}")

    try:
        limite = quantize_2(limite_credito)
        if limite < 0:
            raise ValueError
    except Exception:
        raise ClienteServiceError("El límite de crédito no puede ser negativo")

    if dias_credito < 0:
        raise ClienteServiceError("Los días de crédito no pueden ser negativos")

    db.clientes.update_one(
        {"_id": doc["_id"]},
        {
            "$set": {
                "nombre": nombre,
                "identificacion": identificacion,
                "email": (email or "").strip().lower(),
                "telefono": (telefono or "").strip(),
                "direccion": (direccion or "").strip(),
                "limite_credito": to_decimal128(limite),
                "dias_credito": dias_credito,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    return doc["_id"]


def toggle_cliente(db, id_) -> bool:
    doc = get_cliente_by_id(db, id_)
    if doc is None:
        raise ClienteServiceError("Cliente no encontrado")

    nuevo_estado = not bool(doc.get("activo", True))
    db.clientes.update_one(
        {"_id": doc["_id"]},
        {"$set": {"activo": nuevo_estado, "updated_at": datetime.now(timezone.utc)}},
    )
    return nuevo_estado