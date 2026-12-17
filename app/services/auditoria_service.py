from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from app.models.auditoria import make_auditoria_document


def registrar(
    db,
    *,
    usuario_id,
    usuario_username: str,
    accion: str,
    modulo: str,
    registro_id=None,
    descripcion: str = "",
    ip: str = "",
    user_agent: str = "",
    datos_extra: dict | None = None,
    session=None,
):
    """Registra un evento de auditoría. No debe fallar si hay error de logging."""
    try:
        doc = make_auditoria_document(
            usuario_id=usuario_id,
            usuario_username=usuario_username,
            accion=accion,
            modulo=modulo,
            registro_id=registro_id,
            descripcion=descripcion,
            ip=ip,
            user_agent=user_agent,
            datos_extra=datos_extra or {},
        )
        db.auditoria.insert_one(doc, session=session)
        return doc
    except Exception as exc:
        print(f"[AUDITORIA] Error al registrar: {exc}")
        return None


def listar_eventos(
    db,
    *,
    modulo: Optional[str] = None,
    accion: Optional[str] = None,
    usuario_id: Optional[str] = None,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = 200,
):
    filtro: dict = {}
    if modulo:
        filtro["modulo"] = modulo
    if accion:
        filtro["accion"] = accion
    if usuario_id:
        filtro["usuario_id"] = ObjectId(usuario_id)
    if desde or hasta:
        rango = {}
        if desde:
            from app.utils.accounting import parse_iso_date
            rango["$gte"] = parse_iso_date(desde)
        if hasta:
            from app.utils.accounting import parse_iso_date
            rango["$lte"] = parse_iso_date(hasta)
        if rango:
            filtro["fecha"] = rango
    if q:
        filtro["$or"] = [
            {"usuario_username": {"$regex": q, "$options": "i"}},
            {"descripcion": {"$regex": q, "$options": "i"}},
            {"registro_id": {"$regex": q, "$options": "i"}},
        ]
    return list(db.auditoria.find(filtro).sort("fecha", -1).limit(limit))