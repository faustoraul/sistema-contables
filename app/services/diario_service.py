"""Libro diario: vista cronológica de movimientos desde asientos confirmados."""

from datetime import datetime
from decimal import Decimal
from typing import Optional


class DiarioError(Exception):
    """Error de negocio del libro diario."""


def _parse_iso_date(value: Optional[str]) -> Optional[datetime]:
    """Acepta 'YYYY-MM-DD' o datetime ya parseado."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError as exc:
        raise DiarioError(f"Fecha inválida: {value!r}") from exc


def build_filtro(
    *,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    cuenta_codigo: Optional[str] = None,
    referencia: Optional[str] = None,
    estado: Optional[str] = None,
) -> dict:
    """Construye el filtro de MongoDB. Función pura, testeable."""
    filtro: dict = {}
    rango: dict = {}
    d = _parse_iso_date(desde)
    h = _parse_iso_date(hasta)
    if d:
        rango["$gte"] = d
    if h:
        rango["$lte"] = h
    if rango:
        filtro["fecha"] = rango

    if cuenta_codigo:
        filtro["lineas.cuenta_codigo"] = cuenta_codigo.strip()
    if referencia:
        filtro["referencia"] = {"$regex": referencia.strip(), "$options": "i"}
    if estado:
        filtro["estado"] = estado.strip()
    return filtro


def get_diario(
    db,
    *,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    cuenta_codigo: Optional[str] = None,
    referencia: Optional[str] = None,
    estado: Optional[str] = None,
    limit: int = 500,
):
    """Devuelve movimientos cronológicos con totales generales.

    Aplana cada línea de asiento en un movimiento. Filtra también por
    `cuenta_codigo` a nivel de línea para que la salida sea coherente
    cuando el filtro de cuenta está activo.
    """
    filtro = build_filtro(
        desde=desde,
        hasta=hasta,
        cuenta_codigo=cuenta_codigo,
        referencia=referencia,
        estado=estado,
    )

    cursor = (
        db.asientos.find(filtro)
        .sort([("fecha", 1), ("numero", 1)])
        .limit(limit)
    )

    filtro_cuenta = cuenta_codigo.strip() if cuenta_codigo else None
    movimientos = []
    total_debe = Decimal("0")
    total_haber = Decimal("0")

    for a in cursor:
        for l in a.get("lineas", []):
            if filtro_cuenta and l.get("cuenta_codigo") != filtro_cuenta:
                continue
            debe = l["debe"].to_decimal()
            haber = l["haber"].to_decimal()
            total_debe += debe
            total_haber += haber
            movimientos.append(
                {
                    "asiento_id": a["_id"],
                    "numero": a["numero"],
                    "fecha": a["fecha"],
                    "descripcion": a["descripcion"],
                    "referencia": a.get("referencia", ""),
                    "estado": a["estado"],
                    "cuenta_codigo": l["cuenta_codigo"],
                    "cuenta_nombre": l.get("cuenta_nombre", ""),
                    "concepto": l.get("descripcion", ""),
                    "debe": debe,
                    "haber": haber,
                }
            )

    return {
        "movimientos": movimientos,
        "total_debe": total_debe,
        "total_haber": total_haber,
        "cuadrado": total_debe == total_haber,
        "limit": limit,
        "truncado": len(movimientos) >= limit,
    }