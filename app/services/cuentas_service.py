"""Servicios del catálogo de cuentas contables."""

import re
from datetime import datetime, timezone

from bson import ObjectId

from app.models.cuenta import (
    NATURALEZA_POR_TIPO,
    NATURALEZAS,
    TIPOS,
    make_cuenta_document,
)


class CuentaServiceError(Exception):
    """Error de negocio del catálogo de cuentas."""


_DIGITS_RE = re.compile(r"^\d+$")


def get_by_codigo(db, codigo: str):
    return db.cuentas.find_one({"codigo": (codigo or "").strip()})


def get_by_id(db, id_):
    try:
        return db.cuentas.find_one({"_id": ObjectId(str(id_))})
    except Exception:
        return None


def listar_cuentas(
    db,
    *,
    tipo: str | None = None,
    naturaleza: str | None = None,
    estado: str = "todas",   # "todas" | "activas" | "inactivas"
    q: str | None = None,
):
    filtro: dict = {}
    if tipo:
        filtro["tipo"] = tipo
    if naturaleza:
        filtro["naturaleza"] = naturaleza
    if estado == "activas":
        filtro["activa"] = True
    elif estado == "inactivas":
        filtro["activa"] = False
    if q:
        q = q.strip()
        if q:
            filtro["$or"] = [
                {"codigo": {"$regex": f"^{re.escape(q)}"}},
                {"nombre": {"$regex": re.escape(q), "$options": "i"}},
            ]
    return list(db.cuentas.find(filtro).sort([("codigo", 1)]))


def _validar_codigo(codigo: str) -> str:
    codigo = (codigo or "").strip()
    if not codigo or not _DIGITS_RE.match(codigo):
        raise CuentaServiceError("El código debe ser numérico (solo dígitos)")
    return codigo


def create_cuenta(
    db,
    *,
    codigo: str,
    nombre: str,
    tipo: str,
    naturaleza: str | None = None,
    padre_codigo: str | None = None,
):
    codigo = _validar_codigo(codigo)
    nombre = (nombre or "").strip()
    if not nombre:
        raise CuentaServiceError("El nombre es obligatorio")
    if tipo not in TIPOS:
        raise CuentaServiceError(f"Tipo inválido: {tipo!r}")

    padre_doc = None
    nivel = 1
    if padre_codigo:
        padre_doc = get_by_codigo(db, padre_codigo)
        if padre_doc is None:
            raise CuentaServiceError("La cuenta padre no existe")
        if padre_doc["tipo"] != tipo:
            raise CuentaServiceError(
                f"El tipo debe coincidir con el padre ({padre_doc['tipo']})"
            )
        if not codigo.startswith(padre_doc["codigo"]):
            raise CuentaServiceError(
                "El código debe empezar por el código del padre"
            )
        if len(codigo) <= len(padre_doc["codigo"]):
            raise CuentaServiceError(
                "El código debe ser más largo que el del padre"
            )
        nivel = padre_doc["nivel"] + 1

    if get_by_codigo(db, codigo) is not None:
        raise CuentaServiceError(f"Ya existe una cuenta con el código {codigo}")

    if naturaleza is None:
        naturaleza = NATURALEZA_POR_TIPO[tipo]
    if naturaleza not in NATURALEZAS:
        raise CuentaServiceError(f"Naturaleza inválida: {naturaleza!r}")

    doc = make_cuenta_document(
        codigo=codigo,
        nombre=nombre,
        tipo=tipo,
        naturaleza=naturaleza,
        padre_id=padre_doc["_id"] if padre_doc else None,
        nivel=nivel,
        activa=True,
    )
    return db.cuentas.insert_one(doc).inserted_id


def update_cuenta(db, codigo: str, *, nombre=None, naturaleza=None):
    doc = get_by_codigo(db, codigo)
    if doc is None:
        raise CuentaServiceError("Cuenta no encontrada")

    updates: dict = {}
    if nombre is not None:
        n = nombre.strip()
        if not n:
            raise CuentaServiceError("El nombre no puede quedar vacío")
        updates["nombre"] = n
    if naturaleza is not None:
        if naturaleza not in NATURALEZAS:
            raise CuentaServiceError(f"Naturaleza inválida: {naturaleza!r}")
        updates["naturaleza"] = naturaleza

    if not updates:
        return doc["_id"]

    updates["updated_at"] = datetime.now(timezone.utc)
    db.cuentas.update_one({"_id": doc["_id"]}, {"$set": updates})
    return doc["_id"]


def toggle_cuenta(db, codigo: str) -> bool:
    doc = get_by_codigo(db, codigo)
    if doc is None:
        raise CuentaServiceError("Cuenta no encontrada")

    nuevo = not bool(doc.get("activa", True))
    if not nuevo:  # se va a desactivar
        hijos_activos = db.cuentas.count_documents(
            {"padre_id": doc["_id"], "activa": True}
        )
        if hijos_activos > 0:
            raise CuentaServiceError(
                f"No se puede desactivar: tiene {hijos_activos} subcuenta(s) activa(s)"
            )

    db.cuentas.update_one(
        {"_id": doc["_id"]},
        {"$set": {"activa": nuevo, "updated_at": datetime.now(timezone.utc)}},
    )
    return nuevo