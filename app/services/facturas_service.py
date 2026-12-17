from datetime import datetime, timezone
from bson import ObjectId
from pymongo import ReturnDocument
from bson.decimal128 import Decimal128

from app.models.factura import make_factura_document
from app.services import auditoria_service
from app.utils.money import quantize_2, to_decimal, to_decimal128
from app.utils.datetime_utils import utc_now


class FacturaError(Exception):
    pass


def _oid(v):
    return v if isinstance(v, ObjectId) else ObjectId(str(v))


def _generar_numero_factura(db):
    year = datetime.now(timezone.utc).year
    counter_id = f"facturas-{year}"
    res = db.counters.find_one_and_update(
        {"_id": counter_id}, {"$inc": {"seq": 1}},
        upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"FAC-{year}-{res['seq']:05d}"


def crear_borrador(db, *, cliente_id, fecha, lineas_input, user_id, observaciones=""):
    if not cliente_id:
        raise FacturaError("Debe seleccionar un cliente")
    if not lineas_input:
        raise FacturaError("La factura debe tener al menos una línea")

    cliente = db.clientes.find_one({"_id": _oid(cliente_id)})
    if not cliente or not cliente.get("activo"):
        raise FacturaError("Cliente inválido o inactivo")

    lineas_procesadas = []
    subtotal = 0
    descuento_total = 0
    itbis_total = 0
    total_general = 0

    for li in lineas_input:
        prod_id = _oid(li["producto_id"])
        prod = db.productos.find_one({"_id": prod_id})
        if not prod:
            raise FacturaError("Producto no encontrado")
        
        cat = db.categorias_producto.find_one({"_id": prod["categoria_id"]})
        impuesto = db.impuestos.find_one({"_id": cat["impuesto_id"]}) if cat else None
        tasa_itbis = impuesto["tasa"].to_decimal() if impuesto else 0

        cant = quantize_2(li["cantidad"])
        precio = quantize_2(li["precio_unitario"])
        desc_pct = quantize_2(li.get("descuento_pct", 0))
        
        if cant <= 0 or precio < 0 or desc_pct < 0 or desc_pct > 100:
            raise FacturaError("Valores numéricos inválidos en la línea")

        bruto = cant * precio
        desc_monto = bruto * (desc_pct / 100)
        base = bruto - desc_monto
        itbis_monto = base * tasa_itbis
        total_linea = base + itbis_monto

        subtotal += bruto
        descuento_total += desc_monto
        itbis_total += itbis_monto
        total_general += total_linea

        lineas_procesadas.append({
            "producto_id": prod_id,
            "sku": prod["sku"],
            "nombre": prod["nombre"],
            "cantidad": to_decimal128(cant),
            "precio_unitario": to_decimal128(precio),
            "descuento_pct": to_decimal128(desc_pct),
            "descuento_monto": to_decimal128(desc_monto),
            "tasa_itbis": to_decimal128(tasa_itbis),
            "base": to_decimal128(base),
            "itbis_monto": to_decimal128(itbis_monto),
            "total_linea": to_decimal128(total_linea),
        })

    numero = _generar_numero_factura(db)
    
    if not isinstance(fecha, datetime):
        fecha_dt = datetime.combine(fecha, datetime.min.time()).replace(tzinfo=timezone.utc)
    else:
        fecha_dt = fecha

    doc = make_factura_document(
        numero=numero, 
        cliente_id=_oid(cliente_id), 
        fecha=fecha_dt, 
        lineas=lineas_procesadas,
        subtotal=to_decimal128(subtotal), 
        descuento_total=to_decimal128(descuento_total),
        itbis_total=to_decimal128(itbis_total), 
        total=to_decimal128(total_general),
        user_id=_oid(user_id), 
        observaciones=observaciones
    )
    res = db.facturas.insert_one(doc)
    return res.inserted_id


def listar_facturas(db, *, estado="todas"):
    filtro = {}
    if estado != "todas":
        filtro["estado"] = estado
    return list(db.facturas.find(filtro).sort("fecha", -1))


def get_factura(db, id_):
    try: 
        return db.facturas.find_one({"_id": _oid(id_)})
    except: 
        return None


def confirmar_factura(db, client, factura_id, *, user_id):
    """Confirma una factura: descuenta inventario, genera asientos y CxC."""
    from app.services.cuentas_service import get_by_codigo
    from app.services.asientos_service import create_asiento
    from app.services.cxc_service import crear_cuenta_por_cobrar

    factura = get_factura(db, factura_id)
    if not factura:
        raise FacturaError("Factura no encontrada")
    if factura["estado"] != "borrador":
        raise FacturaError("Solo se pueden confirmar facturas en borrador")

    cliente = db.clientes.find_one({"_id": factura["cliente_id"]})
    if not cliente:
        raise FacturaError("Cliente no encontrado")

    cta_ventas = get_by_codigo(db, "4101")
    cta_itbis = get_by_codigo(db, "2102")
    cta_cxc = get_by_codigo(db, "1103")
    cta_caja = get_by_codigo(db, "1101")
    cta_inv = get_by_codigo(db, "1104")
    cta_costo = get_by_codigo(db, "5101")

    if not all([cta_ventas, cta_itbis, cta_cxc, cta_caja, cta_inv, cta_costo]):
        raise FacturaError("Faltan cuentas contables base en el catálogo")

    condicion = factura.get("condicion_pago", "contado")
    cuenta_debito = cta_cxc["codigo"] if condicion == "credito" else cta_caja["codigo"]

    lineas_asiento_venta = [{
        "cuenta_codigo": cuenta_debito,
        "descripcion": f"Factura {factura['numero']}",
        "debe": factura["total"].to_decimal(),
        "haber": 0
    }]

    base_venta = factura["subtotal"].to_decimal() - factura["descuento_total"].to_decimal()
    if base_venta > 0:
        lineas_asiento_venta.append({
            "cuenta_codigo": cta_ventas["codigo"],
            "descripcion": f"Venta {factura['numero']}",
            "debe": 0,
            "haber": base_venta
        })

    if factura["itbis_total"].to_decimal() > 0:
        lineas_asiento_venta.append({
            "cuenta_codigo": cta_itbis["codigo"],
            "descripcion": f"ITBIS {factura['numero']}",
            "debe": 0,
            "haber": factura["itbis_total"].to_decimal()
        })

    # --- FASE 1: Inventario, Kardex y CxC ---
    costo_total_venta = 0
    cxc_id = None
    productos_afectados = []

    try:
        for linea in factura["lineas"]:
            prod = db.productos.find_one({"_id": linea["producto_id"]})
            if not prod:
                raise FacturaError(f"Producto {linea['nombre']} ya no existe")

            cant = linea["cantidad"].to_decimal()
            if prod["existencia"].to_decimal() < cant:
                raise FacturaError(f"Stock insuficiente de {prod['nombre']}")

            costo_unit = prod["costo_actual"].to_decimal()
            costo_total_venta += (cant * costo_unit)

            nueva_exist = prod["existencia"].to_decimal() - cant
            db.productos.update_one(
                {"_id": prod["_id"]},
                {"$set": {"existencia": to_decimal128(nueva_exist), "updated_at": utc_now()}}
            )
            productos_afectados.append((prod["_id"], cant))

            db.kardex.insert_one({
                "producto_id": prod["_id"],
                "fecha": utc_now(),
                "tipo": "venta",
                "referencia": factura["numero"],
                "cantidad": to_decimal128(cant),
                "costo_unitario": to_decimal128(costo_unit),
                "costo_total": to_decimal128(cant * costo_unit),
                "existencia_saldo": to_decimal128(nueva_exist),
                "costo_promedio_saldo": prod["costo_actual"],
                "created_by": _oid(user_id)
            })

        if condicion == "credito":
            cxc_id = crear_cuenta_por_cobrar(
                db, cliente_id=factura["cliente_id"], factura_id=factura["_id"],
                monto=factura["total"].to_decimal(),
                dias_credito=cliente.get("dias_credito", 30),
            )

        db.facturas.update_one(
            {"_id": factura["_id"]},
            {"$set": {
                "estado": "confirmada",
                "condicion_pago": condicion,
                "confirmed_at": utc_now(),
                "confirmed_by": _oid(user_id),
                "cxc_id": cxc_id
            }}
        )

    except Exception as e:
        # Rollback manual de la Fase 1
        for prod_id, cant in productos_afectados:
            db.productos.update_one(
                {"_id": prod_id},
                {"$inc": {"existencia": to_decimal128(cant)}}
            )
        if cxc_id:
            db.cuentas_por_cobrar.delete_one({"_id": cxc_id})
            db.clientes.update_one(
                {"_id": factura["cliente_id"]},
                {"$inc": {"saldo_actual": to_decimal128(-factura["total"].to_decimal())}}
            )
        raise FacturaError(f"Error al confirmar factura: {str(e)}")

    # --- FASE 2: Asientos contables ---
    try:
        asiento_venta = create_asiento(
            db, client,
            fecha=factura["fecha"],
            descripcion=f"Venta según factura {factura['numero']}",
            referencia=factura["numero"],
            lineas=lineas_asiento_venta,
            user_id=user_id,
            tipo="factura",
            origen={"modulo": "facturacion", "id": factura["_id"]},
            idempotency_key=f"AS-VENTA-{factura['numero']}",
        )

        asiento_costo = None
        if costo_total_venta > 0:
            asiento_costo = create_asiento(
                db, client,
                fecha=factura["fecha"],
                descripcion=f"Costo de venta factura {factura['numero']}",
                referencia=factura["numero"],
                lineas=[
                    {"cuenta_codigo": cta_costo["codigo"], "descripcion": "Costo de venta",
                     "debe": costo_total_venta, "haber": 0},
                    {"cuenta_codigo": cta_inv["codigo"], "descripcion": "Salida de inventario",
                     "debe": 0, "haber": costo_total_venta}
                ],
                user_id=user_id,
                tipo="factura",
                origen={"modulo": "facturacion", "id": factura["_id"]},
                idempotency_key=f"AS-COSTO-{factura['numero']}",
            )

        db.facturas.update_one(
            {"_id": factura["_id"]},
            {"$set": {
                "asiento_venta_id": asiento_venta["_id"],
                "asiento_costo_id": asiento_costo["_id"] if asiento_costo else None
            }}
        )

    except Exception as e:
        # Rollback manual si falla un asiento
        db.facturas.update_one(
            {"_id": factura["_id"]},
            {"$set": {"estado": "borrador", "confirmed_at": None, "confirmed_by": None, "cxc_id": None}}
        )
        for prod_id, cant in productos_afectados:
            db.productos.update_one(
                {"_id": prod_id},
                {"$inc": {"existencia": to_decimal128(cant)}}
            )
        if cxc_id:
            db.cuentas_por_cobrar.delete_one({"_id": cxc_id})
            db.clientes.update_one(
                {"_id": factura["cliente_id"]},
                {"$inc": {"saldo_actual": to_decimal128(-factura["total"].to_decimal())}}
            )
        raise FacturaError(f"Error al generar asientos contables: {str(e)}")

    # Auditoría
    auditoria_service.registrar(
        db,
        usuario_id=user_id,
        usuario_username=str(user_id),
        accion="confirmar",
        modulo="facturacion",
        registro_id=str(factura["_id"]),
        descripcion=f"Factura {factura['numero']} confirmada",
    )

    return True