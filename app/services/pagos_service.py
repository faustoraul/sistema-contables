from datetime import datetime, timezone
from bson import ObjectId
from pymongo import ReturnDocument
from app.services.cuentas_service import get_by_codigo
from app.services.asientos_service import create_asiento
from app.utils.money import quantize_2, to_decimal, to_decimal128
from app.utils.datetime_utils import utc_now

class PagoError(Exception):
    pass

def _oid(v): return v if isinstance(v, ObjectId) else ObjectId(str(v))

def _generar_numero_pago(db):
    year = datetime.now(timezone.utc).year
    counter_id = f"pagos-{year}"
    res = db.counters.find_one_and_update(
        {"_id": counter_id}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"PAG-{year}-{res['seq']:05d}"

def listar_cxp(db, *, estado="pendientes"):
    filtro = {}
    if estado == "pendientes":
        filtro["estado"] = "pendiente"
    elif estado == "pagadas":
        filtro["estado"] = "pagada"
    elif estado == "vencidas":
        filtro["estado"] = "pendiente"
        filtro["fecha_vencimiento"] = {"$lt": utc_now()}

    cursor = db.cuentas_por_pagar.find(filtro).sort("fecha_vencimiento", 1)
    
    resultados = []
    ahora = utc_now()
    for cxp in cursor:
        prov = db.proveedores.find_one({"_id": cxp["proveedor_id"]})
        compra = db.compras.find_one({"_id": cxp["compra_id"]})
        cxp["proveedor_nombre"] = prov["nombre"] if prov else "—"
        cxp["compra_numero"] = compra["numero"] if compra else "—"
        
        # Calculamos si está vencida aquí, no en el HTML
        cxp["esta_vencida"] = cxp["estado"] == "pendiente" and cxp["fecha_vencimiento"] < ahora
        
        resultados.append(cxp)
    return resultados

def get_cxp(db, id_):
    try: return db.cuentas_por_pagar.find_one({"_id": _oid(id_)})
    except: return None

def registrar_pago(db, client, cxp_id, *, monto, user_id, nota="", medio="caja"):
    cxp = get_cxp(db, cxp_id)
    if not cxp: raise PagoError("Cuenta por pagar no encontrada")
    if cxp["estado"] == "pagada": raise PagoError("Esta cuenta ya está pagada")
    
    monto_dec = quantize_2(monto)
    if monto_dec <= 0: raise PagoError("El monto debe ser mayor a cero")
    
    saldo_pendiente = cxp["saldo_pendiente"].to_decimal()
    if monto_dec > saldo_pendiente:
        raise PagoError(f"El pago (${monto_dec}) excede el saldo pendiente (${saldo_pendiente})")

    cta_cxp = get_by_codigo(db, "2101") # Cuentas por Pagar
    cta_caja = get_by_codigo(db, "1101") # Caja

    if not all([cta_cxp, cta_caja]):
        raise PagoError("Faltan cuentas contables base")

    numero_pago = _generar_numero_pago(db)
    
    with client.start_session() as session:
        with session.start_transaction():
            # 1. Actualizar CxP
            nuevo_saldo = saldo_pendiente - monto_dec
            nuevo_estado = "pagada" if nuevo_saldo == 0 else "pendiente"
            
            db.cuentas_por_pagar.update_one(
                {"_id": cxp["_id"]},
                {
                    "$set": {"saldo_pendiente": to_decimal128(nuevo_saldo), "estado": nuevo_estado},
                    "$push": {"pagos": {
                        "fecha": utc_now(),
                        "monto": to_decimal128(monto_dec),
                        "comprobante": numero_pago,
                        "nota": nota
                    }}
                },
                session=session
            )

            # 2. Disminuir saldo del proveedor
            db.proveedores.update_one(
                {"_id": cxp["proveedor_id"]},
                {"$inc": {"saldo_actual": to_decimal128(-monto_dec)}},
                session=session
            )

            # 3. Asiento contable
            lineas_asiento = [
                {"cuenta_codigo": cta_cxp["codigo"], "descripcion": f"Pago CxP {cxp['compra_numero']}", "debe": monto_dec, "haber": 0},
                {"cuenta_codigo": cta_caja["codigo"], "descripcion": f"Pago CxP {cxp['compra_numero']}", "debe": 0, "haber": monto_dec}
            ]

            create_asiento(
                db, client,
                fecha=utc_now(),
                descripcion=f"Pago a proveedor por {cxp['compra_numero']} según {numero_pago}",
                referencia=numero_pago,
                lineas=lineas_asiento,
                user_id=user_id,
                tipo="pago",
                origen={"modulo": "pagos", "id": cxp["_id"]},
                idempotency_key=f"AS-PAGO-{numero_pago}",
                _session=session
            )
            
    return numero_pago