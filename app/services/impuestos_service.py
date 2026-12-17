"""Servicios del catálogo de impuestos (ITBIS)."""

from bson import ObjectId, Decimal128
from datetime import datetime, timezone

from app.models.impuesto import make_impuesto_document
from app.utils.datetime_utils import ensure_utc, utc_now
from app.utils.money import quantize_2, to_decimal


class ImpuestoServiceError(Exception):
    """Error de negocio en el catálogo de impuestos."""


def _oid(value) -> ObjectId:
    return value if isinstance(value, ObjectId) else ObjectId(value)


def list_impuestos(db, solo_activos: bool = False):
    filtro = {"activo": True} if solo_activos else {}
    return list(db.impuestos.find(filtro).sort("codigo", 1))


def get_impuesto_by_id(db, id_):
    return db.impuestos.find_one({"_id": _oid(id_)})


def get_impuesto_by_codigo(db, codigo: str):
    return db.impuestos.find_one({"codigo": (codigo or "").strip().upper()})


def _validate_tasa(tasa) -> Decimal128:
    try:
        t = quantize_2(tasa)
    except ValueError as exc:
        raise ImpuestoServiceError(str(exc)) from exc
    if t < 0 or t > 1:
        raise ImpuestoServiceError("La tasa debe estar entre 0.00 y 1.00 (fracción)")
    # Guardar con 4 decimales para 0.1800
    from decimal import Decimal, ROUND_HALF_EVEN
    t4 = t.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)
    return Decimal128(t4)


def _check_vigencia_solapada(db, codigo: str, desde, hasta, excluir_id=None):
    """Impide solapamiento de vigencias para el mismo código (mismo período)."""
    desde = ensure_utc(desde)
    hasta = ensure_utc(hasta) if hasta else None
    for doc in db.impuestos.find({"codigo": codigo}):
        if excluir_id and doc["_id"] == _oid(excluir_id):
            continue
        d0 = ensure_utc(doc.get("vigencia_desde"))
        d1 = ensure_utc(doc.get("vigencia_hasta"))
        if d1 is None and hasta is None:
            raise ImpuestoServiceError(
                "Ya existe una vigencia abierta para este código"
            )
        # Solapan si (d0 < hasta o hasta es None) y (d1 es None o d1 > desde)
        solapa = (hasta is None or d0 < hasta) and (d1 is None or d1 > desde)
        if solapa:
            raise ImpuestoServiceError(
                f"Vigencia solapada con el impuesto existente {doc['_id']}"
            )


def create_impuesto(
    db,
    *,
    codigo,
    nombre,
    tasa,
    activo=True,
    vigencia_desde=None,
    vigencia_hasta=None,
    descripcion="",
):
    codigo = (codigo or "").strip().upper()
    nombre = (nombre or "").strip()
    if not codigo or len(codigo) < 2:
        raise ImpuestoServiceError("El código del impuesto es obligatorio")
    if not nombre:
        raise ImpuestoServiceError("El nombre del impuesto es obligatorio")
    if get_impuesto_by_codigo(db, codigo) and not vigencia_desde:
        raise ImpuestoServiceError(f"Ya existe el código {codigo}")

    tasa_d = _validate_tasa(tasa)
    desde = ensure_utc(vigencia_desde) or utc_now()
    hasta = ensure_utc(vigencia_hasta) if vigencia_hasta else None
    if hasta and hasta <= desde:
        raise ImpuestoServiceError("La vigencia hasta debe ser posterior a desde")

    _check_vigencia_solapada(db, codigo, desde, hasta)

    doc = make_impuesto_document(
        codigo=codigo,
        nombre=nombre,
        tasa=tasa_d.to_decimal(),
        activo=activo,
        vigencia_desde=desde,
        vigencia_hasta=hasta,
        descripcion=descripcion.strip(),
    )
    doc["tasa"] = tasa_d  # guardamos el Decimal128 final
    return db.impuestos.insert_one(doc).inserted_id


def update_impuesto(
    db,
    id_,
    *,
    nombre=None,
    tasa=None,
    activo=None,
    vigencia_desde=None,
    vigencia_hasta=None,
    descripcion=None,
):
    doc = get_impuesto_by_id(db, id_)
    if doc is None:
        raise ImpuestoServiceError("Impuesto no encontrado")

    updates = {}
    if nombre is not None:
        n = nombre.strip()
        if not n:
            raise ImpuestoServiceError("El nombre no puede quedar vacío")
        updates["nombre"] = n
    if tasa is not None:
        updates["tasa"] = _validate_tasa(tasa)
    if activo is not None:
        updates["activo"] = bool(activo)
    if descripcion is not None:
        updates["descripcion"] = descripcion.strip()
    if vigencia_desde is not None or vigencia_hasta is not None:
        desde = ensure_utc(vigencia_desde) if vigencia_desde else doc["vigencia_desde"]
        hasta = ensure_utc(vigencia_hasta) if vigencia_hasta else doc.get("vigencia_hasta")
        if hasta and hasta <= desde:
            raise ImpuestoServiceError("La vigencia hasta debe ser posterior a desde")
        _check_vigencia_solapada(db, doc["codigo"], desde, hasta, excluir_id=doc["_id"])
        updates["vigencia_desde"] = desde
        updates["vigencia_hasta"] = hasta

    updates["updated_at"] = datetime.now(timezone.utc)
    db.impuestos.update_one({"_id": doc["_id"]}, {"$set": updates})
    return doc["_id"]


def toggle_impuesto(db, id_):
    doc = get_impuesto_by_id(db, id_)
    if doc is None:
        raise ImpuestoServiceError("Impuesto no encontrado")
    nuevo = not bool(doc.get("activo", True))
    db.impuestos.update_one(
        {"_id": doc["_id"]},
        {"$set": {"activo": nuevo, "updated_at": datetime.now(timezone.utc)}},
    )
    return nuevo