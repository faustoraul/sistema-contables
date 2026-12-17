from datetime import datetime, timezone
from bson import ObjectId
from pymongo import ReturnDocument
from bson.decimal128 import Decimal128
from decimal import Decimal, ROUND_HALF_EVEN
from app.models.compra import make_compra_document
from app.services.cxp_service import crear_cuenta_por_pagar
from app.services.cuentas_service import get_by_codigo
from app.utils.money import quantize_2, to_decimal, to_decimal128
from app.utils.datetime_utils import utc_now

class CompraError(Exception):
    pass

def _oid(v): return v if isinstance(v, ObjectId) else ObjectId(str(v))

def _generar_numero_compra(db):
    year = datetime.now(timezone.utc).year
    res = db.counters.find_one_and_update(
        {"_id": f"compras-{year}"}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"COM-{year}-{res['seq']:05d}"

def crear_borrador(db, *, proveedor_id, fecha, lineas_input, condicion_pago, user_id, observaciones=""):
    if not proveedor_id: raise CompraError("Proveedor es obligatorio")
    if not lineas_input: raise CompraError("La compra debe tener al menos una línea")

    prov = db.proveedores.find_one({"_id": _oid(proveedor_id)})
    if not prov or not prov.get("activo"): raise CompraError("Proveedor inválido o inactivo")

    lineas_procesadas = []
    subtotal = Decimal("0")
    itbis_total = Decimal("0")
    total_general = Decimal("0")

    for li in lineas_input:
        prod_id = _oid(li["producto_id"])
        prod = db.productos.find_one({"_id": prod_id})
        if not prod: raise CompraError("Producto no encontrado")

        cat = db.categorias_producto.find_one({"_id": prod["categoria_id"]})
        impuesto = db.impuestos.find_one({"_id": cat["impuesto_id"]}) if cat else None
        tasa_itbis = impuesto["tasa"].to_decimal() if impuesto else Decimal("0")

        cant = quantize_2(li["cantidad"])
        costo = quantize_2(li["costo_unitario"])
        
        base = cant * costo
        itbis = base * tasa_itbis
        total_linea = base + itbis

        subtotal += base
        itbis_total += itbis
        total_general += total_linea

        lineas_procesadas.append({
            "producto_id": prod_id,
            "sku": prod["sku"],
            "nombre": prod["nombre"],
            "cantidad": to_decimal128(cant),
            "costo_unitario": to_decimal128(costo),
            "tasa_itbis": to_decimal128(tasa_itbis),
            "base": to_decimal128(base),
            "itbis_monto": to_decimal128(itbis),
            "total_linea": to_decimal128(total_linea),
        })

    numero = _generar_numero_compra(db)
    
    if not isinstance(fecha, datetime):
        fecha = datetime.combine(fecha, datetime.min.time()).replace(tzinfo=timezone.utc)

    doc = make_compra_document(
        numero=numero, proveedor_id=_oid(proveedor_id), fecha=fecha, lineas=lineas_procesadas,
        subtotal=to_decimal128(subtotal), itbis_total=to_decimal128(itbis_total), total=to_decimal128(total_general),
        condicion_pago=condicion_pago, user_id=_oid(user_id), observaciones=observaciones
    )
    res = db.compras.insert_one(doc)
    return res.inserted_id

def confirmar_compra(db, client, compra_id, *, user_id):
    compra = db.compras.find_one({"_id": _oid(compra_id)})
    if not compra: raise CompraError("Compra no encontrada")
    if compra["estado"] != "borrador": raise CompraError("Solo se confirman borradores")

    # Cuentas contables
    cta_inv = get_by_codigo(db, "1104")
    cta_itbis = get_by_codigo(db, "1105") # ITBIS Adelantado (Activo)
    cta_cxp = get_by_codigo(db, "2101")
    cta_caja = get_by_codigo(db, "1101")
    
    if not all([cta_inv, cta_itbis, cta_cxp, cta_caja]):
        raise CompraError("Faltan cuentas contables base")

    lineas_asiento = []
    
    # Débitos (Inventario e ITBIS)
    if compra["subtotal"].to_decimal() > 0:
        lineas_asiento.append({"cuenta_codigo": cta_inv["codigo"], "descripcion": f"Compra {compra['numero']}", "debe": compra["subtotal"].to_decimal(), "haber": 0})
    if compra["itbis_total"].to_decimal() > 0:
        lineas_asiento.append({"cuenta_codigo": cta_itbis["codigo"], "descripcion": f"ITBIS {compra['numero']}", "debe": compra["itbis_total"].to_decimal(), "haber": 0})

    # Crédito (Caja o CxP)
    cuenta_credito = cta_cxp["codigo"] if compra["condicion_pago"] == "credito" else cta_caja["codigo"]
    lineas_asiento.append({"cuenta_codigo": cuenta_credito, "descripcion": f"Pago compra {compra['numero']}", "debe": 0, "haber": compra["total"].to_decimal()})

    with client.start_session() as session:
        with session.start_transaction():
            # 1. Sumar inventario y recalcular costo promedio
            for linea in compra["lineas"]:
                prod = db.productos.find_one({"_id": linea["producto_id"]}, session=session)
                cant = linea["cantidad"].to_decimal()
                costo_entrada = linea["costo_unitario"].to_decimal()
                
                exist_act = prod["existencia"].to_decimal()
                costo_act = prod["costo_actual"].to_decimal()
                
                nueva_exist = exist_act + cant
                valor_act = exist_act * costo_act
                valor_entrada = cant * costo_entrada
                
                nuevo_costo = (valor_act + valor_entrada) / nueva_exist
                nuevo_costo = nuevo_costo.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)

                db.productos.update_one(
                    {"_id": prod["_id"]},
                    {"$set": {"existencia": to_decimal128(nueva_exist), "costo_actual": to_decimal128(nuevo_costo), "updated_at": utc_now()}},
                    session=session
                )
                
                db.kardex.insert_one({
                    "producto_id": prod["_id"], "fecha": utc_now(), "tipo": "compra",
                    "referencia": compra["numero"], "cantidad": to_decimal128(cant),
                    "costo_unitario": to_decimal128(costo_entrada), "costo_total": to_decimal128(cant * costo_entrada),
                    "existencia_saldo": to_decimal128(nueva_exist), "costo_promedio_saldo": to_decimal128(nuevo_costo),
                    "created_by": _oid(user_id)
                }, session=session)

            # 2. Asiento Contable
            from app.services.asientos_service import create_asiento
            asiento = create_asiento(
                db, client, fecha=compra["fecha"], descripcion=f"Compra según {compra['numero']}",
                referencia=compra["numero"], lineas=lineas_asiento, user_id=user_id,
                tipo="compra", origen={"modulo": "compras", "id": compra["_id"]},
                idempotency_key=f"AS-COMPRA-{compra['numero']}", _session=session
            )

            # 3. CxP si es crédito
            cxp_id = None
            if compra["condicion_pago"] == "credito":
                cxp_id = crear_cuenta_por_pagar(
                    db, proveedor_id=compra["proveedor_id"], compra_id=compra["_id"],
                    monto=compra["total"].to_decimal(), session=session
                )

            # 4. Actualizar estado
            db.compras.update_one(
                {"_id": compra["_id"]},
                {"$set": {"estado": "confirmada", "confirmed_at": utc_now(), "confirmed_by": _oid(user_id),
                          "asiento_compra_id": asiento["_id"], "cxp_id": cxp_id}},
                session=session
            )
    return True