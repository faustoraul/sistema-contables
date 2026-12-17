"""Libro mayor: movimientos de una cuenta con saldo inicial y corrido."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from app.utils.accounting import delta_natural, parse_iso_date


class MayorError(Exception):
    """Error de negocio del libro mayor."""


def get_mayor(
    db,
    cuenta_codigo: str,
    *,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    limit: int = 5000,
) -> dict:
    codigo = (cuenta_codigo or "").strip()
    if not codigo:
        raise MayorError("Debes seleccionar una cuenta")

    cuenta = db.cuentas.find_one({"codigo": codigo})
    if cuenta is None:
        raise MayorError(f"La cuenta {codigo} no existe")

    naturaleza = cuenta["naturaleza"]
    desde_dt = parse_iso_date(desde)
    hasta_dt = parse_iso_date(hasta)
    if desde_dt and hasta_dt and desde_dt > hasta_dt:
        raise MayorError("La fecha 'desde' no puede ser posterior a 'hasta'")

    saldo_inicial = Decimal("0")
    if desde_dt is not None:
        filtro_inicial = {
            "lineas.cuenta_codigo": codigo,
            "fecha": {"$lt": desde_dt},
        }
        for a in db.asientos.find(filtro_inicial):
            for l in a["lineas"]:
                if l["cuenta_codigo"] == codigo:
                    saldo_inicial += delta_natural(
                        l["debe"].to_decimal(),
                        l["haber"].to_decimal(),
                        naturaleza,
                    )

    filtro: dict = {"lineas.cuenta_codigo": codigo}
    rango: dict = {}
    if desde_dt is not None:
        rango["$gte"] = desde_dt
    if hasta_dt is not None:
        rango["$lte"] = hasta_dt
    if rango:
        filtro["fecha"] = rango

    movimientos = []
    saldo_acumulado = saldo_inicial
    total_debe = Decimal("0")
    total_haber = Decimal("0")

    cursor = (
        db.asientos.find(filtro)
        .sort([("fecha", 1), ("numero", 1)])
        .limit(limit)
    )
    for a in cursor:
        for l in a["lineas"]:
            if l["cuenta_codigo"] != codigo:
                continue
            debe = l["debe"].to_decimal()
            haber = l["haber"].to_decimal()
            saldo_acumulado += delta_natural(debe, haber, naturaleza)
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
                    "concepto": l.get("descripcion", ""),
                    "debe": debe,
                    "haber": haber,
                    "saldo": saldo_acumulado,
                }
            )

    return {
        "cuenta": cuenta,
        "saldo_inicial": saldo_inicial,
        "total_debe": total_debe,
        "total_haber": total_haber,
        "saldo_final": saldo_acumulado,
        "movimientos": movimientos,
        "truncado": len(movimientos) >= limit,
        "desde": desde_dt,
        "hasta": hasta_dt,
    }