"""Balance de comprobación: saldos iniciales, movimientos y saldos finales."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from app.utils.accounting import delta_natural, parse_iso_date


class BalanceError(Exception):
    """Error de negocio del balance de comprobación."""


def _presentar_saldo(saldo_natural: Decimal, naturaleza: str) -> tuple[Decimal, Decimal]:
    """Devuelve (deudor, acreedor) para el saldo en signo natural."""
    if saldo_natural >= 0:
        if naturaleza == "deudora":
            return saldo_natural, Decimal("0")
        return Decimal("0"), saldo_natural
    if naturaleza == "deudora":
        return Decimal("0"), abs(saldo_natural)
    return abs(saldo_natural), Decimal("0")


def get_balance_comprobacion(
    db,
    *,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    solo_con_movimiento: bool = True,
) -> dict:
    desde_dt = parse_iso_date(desde)
    hasta_dt = parse_iso_date(hasta)
    if desde_dt and hasta_dt and desde_dt > hasta_dt:
        raise BalanceError("La fecha 'desde' no puede ser posterior a 'hasta'")

    cuentas = list(db.cuentas.find({"activa": True}).sort("codigo", 1))

    resultados = []
    totales = {
        "inicial_deudor": Decimal("0"),
        "inicial_acreedor": Decimal("0"),
        "debe": Decimal("0"),
        "haber": Decimal("0"),
        "final_deudor": Decimal("0"),
        "final_acreedor": Decimal("0"),
    }

    for cuenta in cuentas:
        codigo = cuenta["codigo"]
        naturaleza = cuenta["naturaleza"]

        # 1) Saldo inicial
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

        # 2) Movimientos en el rango
        filtro: dict = {"lineas.cuenta_codigo": codigo}
        rango: dict = {}
        if desde_dt is not None:
            rango["$gte"] = desde_dt
        if hasta_dt is not None:
            rango["$lte"] = hasta_dt
        if rango:
            filtro["fecha"] = rango

        debe_rango = Decimal("0")
        haber_rango = Decimal("0")
        for a in db.asientos.find(filtro):
            for l in a["lineas"]:
                if l["cuenta_codigo"] == codigo:
                    debe_rango += l["debe"].to_decimal()
                    haber_rango += l["haber"].to_decimal()

        if (
            solo_con_movimiento
            and saldo_inicial == 0
            and debe_rango == 0
            and haber_rango == 0
        ):
            continue

        saldo_final_natural = saldo_inicial + delta_natural(
            debe_rango, haber_rango, naturaleza
        )

        init_deudor, init_acreedor = _presentar_saldo(saldo_inicial, naturaleza)
        final_deudor, final_acreedor = _presentar_saldo(saldo_final_natural, naturaleza)

        resultados.append(
            {
                "cuenta": cuenta,
                "saldo_inicial_natural": saldo_inicial,
                "inicial_deudor": init_deudor,
                "inicial_acreedor": init_acreedor,
                "debe": debe_rango,
                "haber": haber_rango,
                "saldo_final_natural": saldo_final_natural,
                "final_deudor": final_deudor,
                "final_acreedor": final_acreedor,
            }
        )

        totales["inicial_deudor"] += init_deudor
        totales["inicial_acreedor"] += init_acreedor
        totales["debe"] += debe_rango
        totales["haber"] += haber_rango
        totales["final_deudor"] += final_deudor
        totales["final_acreedor"] += final_acreedor

    return {
        "resultados": resultados,
        "totales": totales,
        "cuadrado_inicial": totales["inicial_deudor"] == totales["inicial_acreedor"],
        "cuadrado_movimientos": totales["debe"] == totales["haber"],
        "cuadrado_final": totales["final_deudor"] == totales["final_acreedor"],
        "desde": desde_dt,
        "hasta": hasta_dt,
    }