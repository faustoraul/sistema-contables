"""Servicios de períodos contables con control de concurrencia."""

from datetime import datetime, timezone
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.models.periodo import make_periodo_document
from app.utils.datetime_utils import utc_now
from app.services import auditoria_service


class PeriodoError(Exception):
    pass


def _oid(v):
    return v if isinstance(v, ObjectId) else ObjectId(str(v))


def get_periodo(db, anio: int, mes: int):
    return db.periodos.find_one({"anio": anio, "mes": mes})


def get_or_create_open_periodo(db, anio: int, mes: int, session=None):
    """Devuelve el período o lo crea abierto. Idempotente bajo concurrencia."""
    if not (1 <= mes <= 12):
        raise PeriodoError(f"Mes inválido: {mes}")

    existente = db.periodos.find_one({"anio": anio, "mes": mes}, session=session)
    if existente is not None:
        return existente

    doc = make_periodo_document(anio, mes)
    try:
        result = db.periodos.insert_one(doc, session=session)
        doc["_id"] = result.inserted_id
        return doc
    except DuplicateKeyError:
        return db.periodos.find_one({"anio": anio, "mes": mes}, session=session)


def validar_periodo_abierto(periodo):
    if periodo["estado"] == "cerrado":
        raise PeriodoError(f"El período {periodo['anio']}-{periodo['mes']:02d} está cerrado")
    if periodo["estado"] == "bloqueado":
        raise PeriodoError(f"El período {periodo['anio']}-{periodo['mes']:02d} está bloqueado")


def cerrar_periodo(db, anio: int, mes: int, user_id) -> None:
    """Cierra un período abierto. Serializa con la escritura de control."""
    doc = get_periodo(db, anio, mes)
    if doc is None:
        raise PeriodoError("Período no encontrado")
    if doc["estado"] != "abierto":
        raise PeriodoError(f"El período ya está {doc['estado']}")

    # Escritura de control común para serializar con asientos concurrentes
    db.control_cierres.update_one(
        {"_id": f"{anio}-{mes:02d}"},
        {"$set": {"cerrando": True, "actualizado_en": utc_now()}},
        upsert=True,
    )

    try:
        db.periodos.update_one(
            {"_id": doc["_id"]},
            {"$set": {
                "estado": "cerrado",
                "closed_at": utc_now(),
                "closed_by": _oid(user_id),
            }},
        )
        auditoria_service.registrar(
            db,
            usuario_id=user_id,
            usuario_username=str(user_id),
            accion="editar",
            modulo="contabilidad",
            registro_id=str(doc["_id"]),
            descripcion=f"Período {anio}-{mes:02d} cerrado",
        )
    finally:
        db.control_cierres.update_one(
            {"_id": f"{anio}-{mes:02d}"},
            {"$set": {"cerrando": False}},
        )


def bloquear_periodo(db, anio: int, mes: int, user_id) -> None:
    """Bloquea un período (no permite ni reversiones)."""
    doc = get_periodo(db, anio, mes)
    if doc is None:
        raise PeriodoError("Período no encontrado")
    if doc["estado"] == "bloqueado":
        raise PeriodoError("El período ya está bloqueado")

    db.control_cierres.update_one(
        {"_id": f"{anio}-{mes:02d}"},
        {"$set": {"bloqueando": True, "actualizado_en": utc_now()}},
        upsert=True,
    )
    try:
        db.periodos.update_one(
            {"_id": doc["_id"]},
            {"$set": {
                "estado": "bloqueado",
                "closed_at": doc.get("closed_at") or utc_now(),
                "closed_by": doc.get("closed_by") or _oid(user_id),
            }},
        )
        auditoria_service.registrar(
            db,
            usuario_id=user_id,
            usuario_username=str(user_id),
            accion="editar",
            modulo="contabilidad",
            registro_id=str(doc["_id"]),
            descripcion=f"Período {anio}-{mes:02d} bloqueado",
        )
    finally:
        db.control_cierres.update_one(
            {"_id": f"{anio}-{mes:02d}"},
            {"$set": {"bloqueando": False}},
        )


def reabrir_periodo(db, anio: int, mes: int, user_id) -> None:
    """Reabre un período cerrado (solo si no está bloqueado)."""
    doc = get_periodo(db, anio, mes)
    if doc is None:
        raise PeriodoError("Período no encontrado")
    if doc["estado"] == "bloqueado":
        raise PeriodoError("No se puede reabrir un período bloqueado")
    if doc["estado"] == "abierto":
        raise PeriodoError("El período ya está abierto")

    db.periodos.update_one(
        {"_id": doc["_id"]},
        {"$set": {
            "estado": "abierto",
            "reopened_at": utc_now(),
            "closed_at": None,
            "closed_by": None,
        }},
    )
    auditoria_service.registrar(
        db,
        usuario_id=user_id,
        usuario_username=str(user_id),
        accion="editar",
        modulo="contabilidad",
        registro_id=str(doc["_id"]),
        descripcion=f"Período {anio}-{mes:02d} reabierto",
    )