from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.utils.datetime_utils import utc_now


def _rango_mes_actual():
    hoy = date.today()
    inicio = datetime(hoy.year, hoy.month, 1, tzinfo=timezone.utc)
    fin = datetime(hoy.year, hoy.month + 1, 1, tzinfo=timezone.utc) if hoy.month < 12 \
        else datetime(hoy.year + 1, 1, 1, tzinfo=timezone.utc)
    return inicio, fin


def _sumar(cursor, campo):
    total = Decimal("0")
    for doc in cursor:
        val = doc.get(campo)
        if val is None:
            continue
        if hasattr(val, "to_decimal"):
            total += val.to_decimal()
        else:
            total += Decimal(str(val))
    return total


def obtener_indicadores(db) -> dict:
    inicio_mes, fin_mes = _rango_mes_actual()
    ahora = utc_now()

    # --- Ventas del mes (facturas confirmadas) ---
    ventas_mes_docs = list(db.facturas.find({
        "estado": "confirmada",
        "fecha": {"$gte": inicio_mes, "$lt": fin_mes},
    }))
    total_ventas_mes = _sumar(ventas_mes_docs, "total")
    num_facturas_mes = len(ventas_mes_docs)

    # --- Compras del mes ---
    compras_mes_docs = list(db.compras.find({
        "estado": "confirmada",
        "fecha": {"$gte": inicio_mes, "$lt": fin_mes},
    }))
    total_compras_mes = _sumar(compras_mes_docs, "total")

    # --- Gastos del mes ---
    gastos_mes_docs = list(db.gastos.find({
        "fecha": {"$gte": inicio_mes, "$lt": fin_mes},
    }))
    total_gastos_mes = _sumar(gastos_mes_docs, "monto")

    # --- Utilidad estimada (ventas - costo de ventas - gastos) ---
    # Costo de ventas: usamos la cuenta 5101 de los asientos del mes
    asientos_mes = list(db.asientos.find({
        "fecha": {"$gte": inicio_mes, "$lt": fin_mes},
        "estado": "confirmado",
    }))
    costo_ventas_mes = Decimal("0")
    for a in asientos_mes:
        for l in a["lineas"]:
            if l["cuenta_codigo"] == "5101":
                costo_ventas_mes += l["debe"].to_decimal() - l["haber"].to_decimal()

    utilidad_estimada = total_ventas_mes - costo_ventas_mes - total_gastos_mes

    # --- Saldos globales (histórico hasta hoy) ---
    def saldo_cuenta(codigo, naturaleza="deudora"):
        saldo = Decimal("0")
        for a in db.asientos.find({"estado": "confirmado", "lineas.cuenta_codigo": codigo}):
            for l in a["lineas"]:
                if l["cuenta_codigo"] == codigo:
                    d = l["debe"].to_decimal()
                    h = l["haber"].to_decimal()
                    saldo += (d - h) if naturaleza == "deudora" else (h - d)
        return saldo

    saldo_caja = saldo_cuenta("1101", "deudora")
    saldo_banco = saldo_cuenta("1102", "deudora")
    saldo_cxc = saldo_cuenta("1103", "deudora")
    saldo_cxp = saldo_cuenta("2101", "acreedora")

    # --- Facturas pendientes/vencidas ---
    cxc_pendientes = list(db.cuentas_por_cobrar.find({"estado": "pendiente"}))
    total_cxc_pendiente = _sumar(cxc_pendientes, "saldo_pendiente")
    cxc_vencidas = [c for c in cxc_pendientes if c["fecha_vencimiento"] < ahora]
    total_cxc_vencida = _sumar(cxc_vencidas, "saldo_pendiente")

    # --- Proveedores pendientes ---
    cxp_pendientes = list(db.cuentas_por_pagar.find({"estado": "pendiente"}))
    total_cxp_pendiente = _sumar(cxp_pendientes, "saldo_pendiente")

    # --- Stock bajo ---
    productos_bajo_stock = list(db.productos.find({
        "activo": True,
        "$expr": {"$lte": ["$existencia", "$minimo"]}
    }).sort("existencia", 1).limit(10))

    # --- Últimas operaciones (facturas + compras) ---
    ultimas_facturas = list(db.facturas.find({"estado": "confirmada"}).sort("fecha", -1).limit(5))
    ultimas_compras = list(db.compras.find({"estado": "confirmada"}).sort("fecha", -1).limit(5))

    # Enriquecer con nombres
    clientes_ids = [f["cliente_id"] for f in ultimas_facturas]
    clientes = {c["_id"]: c["nombre"] for c in db.clientes.find({"_id": {"$in": clientes_ids}})}
    for f in ultimas_facturas:
        f["cliente_nombre"] = clientes.get(f["cliente_id"], "—")

    proveedores_ids = [c["proveedor_id"] for c in ultimas_compras]
    proveedores = {p["_id"]: p["nombre"] for p in db.proveedores.find({"_id": {"$in": proveedores_ids}})}
    for c in ultimas_compras:
        c["proveedor_nombre"] = proveedores.get(c["proveedor_id"], "—")

    # --- Ventas últimos 6 meses (para gráfico) ---
    ventas_por_mes = []
    hoy = date.today()
    for i in range(5, -1, -1):
        year = hoy.year
        mes = hoy.month - i
        while mes <= 0:
            mes += 12
            year -= 1
        inicio = datetime(year, mes, 1, tzinfo=timezone.utc)
        fin = datetime(year, mes + 1, 1, tzinfo=timezone.utc) if mes < 12 \
            else datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        docs = list(db.facturas.find({
            "estado": "confirmada",
            "fecha": {"$gte": inicio, "$lt": fin},
        }))
        total = _sumar(docs, "total")
        ventas_por_mes.append({
            "mes": f"{year}-{mes:02d}",
            "total": float(total),
        })

    return {
        "total_ventas_mes": total_ventas_mes,
        "num_facturas_mes": num_facturas_mes,
        "total_compras_mes": total_compras_mes,
        "total_gastos_mes": total_gastos_mes,
        "utilidad_estimada": utilidad_estimada,
        "saldo_caja": saldo_caja,
        "saldo_banco": saldo_banco,
        "saldo_cxc": saldo_cxc,
        "saldo_cxp": saldo_cxp,
        "total_cxc_pendiente": total_cxc_pendiente,
        "total_cxc_vencida": total_cxc_vencida,
        "num_cxc_vencidas": len(cxc_vencidas),
        "total_cxp_pendiente": total_cxp_pendiente,
        "productos_bajo_stock": productos_bajo_stock,
        "ultimas_facturas": ultimas_facturas,
        "ultimas_compras": ultimas_compras,
        "ventas_por_mes": ventas_por_mes,
    }