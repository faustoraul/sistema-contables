from datetime import datetime, date
from decimal import Decimal
import csv
import io
from flask import Response

from app.utils.accounting import parse_iso_date


def _get_saldo_natural(db, cuenta, fecha_corte=None, desde=None, hasta=None):
    """Calcula el saldo natural de una cuenta (deudor o acreedor) en un rango o fecha."""
    filtro = {"lineas.cuenta_codigo": cuenta["codigo"]}
    rango = {}
    if desde:
        rango["$gte"] = desde
    if hasta:
        rango["$lte"] = hasta
    if rango:
        filtro["fecha"] = rango

    saldo = Decimal("0")
    for asiento in db.asientos.find(filtro):
        for linea in asiento["lineas"]:
            if linea["cuenta_codigo"] == cuenta["codigo"]:
                debe = linea["debe"].to_decimal()
                haber = linea["haber"].to_decimal()
                if cuenta["naturaleza"] == "deudora":
                    saldo += (debe - haber)
                else:
                    saldo += (haber - debe)
    return saldo


def generar_estado_resultados(db, *, desde_str: str, hasta_str: str) -> dict:
    desde = parse_iso_date(desde_str)
    hasta = parse_iso_date(hasta_str)
    if not desde or not hasta:
        raise ValueError("Debe proporcionar un rango de fechas válido")

    cuentas_ingreso = list(db.cuentas.find({"tipo": "ingreso", "activa": True}).sort("codigo", 1))
    cuentas_costo = list(db.cuentas.find({"tipo": "costo", "activa": True}).sort("codigo", 1))
    cuentas_gasto = list(db.cuentas.find({"tipo": "gasto", "activa": True}).sort("codigo", 1))

    ingresos = []
    total_ingresos = Decimal("0")
    for c in cuentas_ingreso:
        saldo = _get_saldo_natural(db, c, desde=desde, hasta=hasta)
        if saldo != 0:
            ingresos.append({"cuenta": c, "saldo": saldo})
            total_ingresos += saldo

    costos = []
    total_costos = Decimal("0")
    for c in cuentas_costo:
        saldo = _get_saldo_natural(db, c, desde=desde, hasta=hasta)
        if saldo != 0:
            costos.append({"cuenta": c, "saldo": saldo})
            total_costos += saldo

    gastos = []
    total_gastos = Decimal("0")
    for c in cuentas_gasto:
        saldo = _get_saldo_natural(db, c, desde=desde, hasta=hasta)
        if saldo != 0:
            gastos.append({"cuenta": c, "saldo": saldo})
            total_gastos += saldo

    utilidad_bruta = total_ingresos - total_costos
    utilidad_neta = utilidad_bruta - total_gastos

    return {
        "desde": desde, "hasta": hasta,
        "ingresos": ingresos, "total_ingresos": total_ingresos,
        "costos": costos, "total_costos": total_costos,
        "gastos": gastos, "total_gastos": total_gastos,
        "utilidad_bruta": utilidad_bruta,
        "utilidad_neta": utilidad_neta
    }


def generar_balance_general(db, *, hasta_str: str) -> dict:
    hasta = parse_iso_date(hasta_str)
    if not hasta:
        raise ValueError("Debe proporcionar una fecha de corte válida")

    cuentas_activo = list(db.cuentas.find({"tipo": "activo", "activa": True}).sort("codigo", 1))
    cuentas_pasivo = list(db.cuentas.find({"tipo": "pasivo", "activa": True}).sort("codigo", 1))
    cuentas_patrimonio = list(db.cuentas.find({"tipo": "patrimonio", "activa": True}).sort("codigo", 1))
    cuentas_ingreso = list(db.cuentas.find({"tipo": "ingreso", "activa": True}).sort("codigo", 1))
    cuentas_costo = list(db.cuentas.find({"tipo": "costo", "activa": True}).sort("codigo", 1))
    cuentas_gasto = list(db.cuentas.find({"tipo": "gasto", "activa": True}).sort("codigo", 1))

    activos = []
    total_activos = Decimal("0")
    for c in cuentas_activo:
        saldo = _get_saldo_natural(db, c, hasta=hasta)
        if saldo != 0:
            activos.append({"cuenta": c, "saldo": saldo})
            total_activos += saldo

    pasivos = []
    total_pasivos = Decimal("0")
    for c in cuentas_pasivo:
        saldo = _get_saldo_natural(db, c, hasta=hasta)
        if saldo != 0:
            pasivos.append({"cuenta": c, "saldo": saldo})
            total_pasivos += saldo

    patrimonio = []
    total_patrimonio = Decimal("0")
    for c in cuentas_patrimonio:
        saldo = _get_saldo_natural(db, c, hasta=hasta)
        if saldo != 0:
            patrimonio.append({"cuenta": c, "saldo": saldo})
            total_patrimonio += saldo

    # Calcular utilidad del ejercicio (Ingresos - Costos - Gastos)
    total_ingresos = Decimal("0")
    for c in cuentas_ingreso:
        total_ingresos += _get_saldo_natural(db, c, hasta=hasta)

    total_costos = Decimal("0")
    for c in cuentas_costo:
        total_costos += _get_saldo_natural(db, c, hasta=hasta)

    total_gastos = Decimal("0")
    for c in cuentas_gasto:
        total_gastos += _get_saldo_natural(db, c, hasta=hasta)

    utilidad_ejercicio = total_ingresos - total_costos - total_gastos

    # Incluir utilidad del ejercicio en el patrimonio
    if utilidad_ejercicio != 0:
        patrimonio.append({
            "cuenta": {"codigo": "3.1", "nombre": "Resultados del Ejercicio"},
            "saldo": utilidad_ejercicio
        })
        total_patrimonio += utilidad_ejercicio

    total_pasivo_patrimonio = total_pasivos + total_patrimonio

    return {
        "hasta": hasta,
        "activos": activos, "total_activos": total_activos,
        "pasivos": pasivos, "total_pasivos": total_pasivos,
        "patrimonio": patrimonio, "total_patrimonio": total_patrimonio,
        "total_pasivo_patrimonio": total_pasivo_patrimonio,
        "cuadrado": total_activos == total_pasivo_patrimonio,
    }


def generar_reporte_ventas(db, *, desde_str: str, hasta_str: str):
    desde = parse_iso_date(desde_str)
    hasta = parse_iso_date(hasta_str)
    filtro = {"estado": "confirmada"}
    if desde and hasta:
        filtro["fecha"] = {"$gte": desde, "$lte": hasta}
    facturas = list(db.facturas.find(filtro).sort("fecha", 1))
    total_monto = Decimal("0")
    total_itbis = Decimal("0")
    for f in facturas:
        total_monto += f["total"].to_decimal()
        total_itbis += f["itbis_total"].to_decimal()
    return {
        "facturas": facturas, "total_monto": total_monto,
        "total_itbis": total_itbis, "desde": desde, "hasta": hasta
    }


def generar_reporte_compras(db, *, desde_str: str, hasta_str: str):
    desde = parse_iso_date(desde_str)
    hasta = parse_iso_date(hasta_str)
    filtro = {"estado": "confirmada"}
    if desde and hasta:
        filtro["fecha"] = {"$gte": desde, "$lte": hasta}
    compras = list(db.compras.find(filtro).sort("fecha", 1))
    total_monto = Decimal("0")
    total_itbis = Decimal("0")
    for c in compras:
        total_monto += c["total"].to_decimal()
        total_itbis += c["itbis_total"].to_decimal()
    return {
        "compras": compras, "total_monto": total_monto,
        "total_itbis": total_itbis, "desde": desde, "hasta": hasta
    }


def generar_reporte_inventario(db):
    productos = list(db.productos.find({"activo": True}).sort("nombre", 1))
    total_costo = Decimal("0")
    total_venta = Decimal("0")
    for p in productos:
        cant = p["existencia"].to_decimal()
        costo = p["costo_actual"].to_decimal()
        precio = p["precio_venta"].to_decimal()
        total_costo += (cant * costo)
        total_venta += (cant * precio)
    return {
        "productos": productos, "total_costo": total_costo,
        "total_venta": total_venta
    }


def exportar_ventas_csv(db, desde_str, hasta_str):
    data = generar_reporte_ventas(db, desde_str=desde_str, hasta_str=hasta_str)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Número', 'Fecha', 'Cliente ID', 'Total', 'ITBIS'])
    for f in data["facturas"]:
        num = f"' {f['numero']}" if f['numero'].startswith(('=','+','-','@')) else f['numero']
        writer.writerow([num, f['fecha'].strftime('%Y-%m-%d'),
                         str(f['cliente_id']), f['total'].to_decimal(),
                         f['itbis_total'].to_decimal()])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-disposition": "attachment; filename=reporte_ventas.csv"})


def exportar_compras_csv(db, desde_str, hasta_str):
    data = generar_reporte_compras(db, desde_str=desde_str, hasta_str=hasta_str)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Número', 'Fecha', 'Proveedor ID', 'Total', 'ITBIS'])
    for c in data["compras"]:
        num = f"' {c['numero']}" if c['numero'].startswith(('=','+','-','@')) else c['numero']
        writer.writerow([num, c['fecha'].strftime('%Y-%m-%d'),
                         str(c['proveedor_id']), c['total'].to_decimal(),
                         c['itbis_total'].to_decimal()])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-disposition": "attachment; filename=reporte_compras.csv"})