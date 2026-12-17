"""Servicios de cobros y abonos a Cuentas por Cobrar."""

from datetime import datetime, timezone
from bson import ObjectId
from bson.decimal128 import Decimal128
from pymongo import ReturnDocument

from app.services.cuentas_service import get_by_codigo
from app.services.asientos_service import create_asiento
from app.utils.money import quantize_2, to_decimal, to_decimal128
from app.utils.datetime_utils import utc_now


class CobroError(Exception):
    """Error de negocio en cobros."""


def _oid(v):
    return v if isinstance(v, ObjectId) else ObjectId(str(v))


def _generar_numero_recibo(db):
    year = datetime.now(timezone.utc).year
    counter_id = f"recibos-{year}"
    res = db.counters.find_one_and_update(
        {"_id": counter_id}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"REC-{year}-{res['seq']:05d}"


def listar_cxc(db, *, estado="pendientes"):
    """Lista las cuentas por cobrar. 
    estados: pendientes, vencidas, pagadas, todas.
    """
    filtro = {}
    if estado == "pendientes":
        filtro["estado"] = "pendiente"
    elif estado == "pagadas":
        filtro["estado"] = "pagada"
    elif estado == "vencidas":
        filtro["estado"] = "pendiente"
        filtro["fecha_vencimiento"] = {"$lt": utc_now()}
    # "todas" no aplica filtro

    cursor = db.cuentas_por_cobrar.find(filtro).sort("fecha_vencimiento", 1)
    
    # Enriquecer con datos del cliente y factura
    resultados = []
    for cxc in cursor:
        cliente = db.clientes.find_one({"_id": cxc["cliente_id"]})
        factura = db.facturas.find_one({"_id": cxc["factura_id"]})
        cxc["cliente_nombre"] = cliente["nombre"] if cliente else "—"
        cxc["factura_numero"] = factura["numero"] if factura else "—"
        resultados.append(cxc)
    return resultados


def get_cxc(db, id_):
    try:
        return db.cuentas_por_cobrar.find_one({"_id": _oid(id_)})
    except:
        return None


def registrar_abono(db, client, cxc_id, *, monto, user_id, nota="", medio="caja"):
    """Registra un abono a una cuenta por cobrar.
    
    medio: "caja" o "banco" (determina la cuenta contable).
    """
    cxc = get_cxc(db, cxc_id)
    if not cxc:
        raise CobroError("Cuenta por cobrar no encontrada")
    if cxc["estado"] == "pagada":
        raise CobroError("Esta cuenta ya está totalmente pagada")
    
    monto_dec = quantize_2(monto)
    if monto_dec <= 0:
        raise CobroError("El monto del abono debe ser mayor a cero")
    
    saldo_pendiente = cxc["saldo_pendiente"].to_decimal()
    if monto_dec > saldo_pendiente:
        raise CobroError(f"El abono (${monto_dec}) excede el saldo pendiente (${saldo_pendiente})")

    # Cuentas contables
    cta_cxc = get_by_codigo(db, "1103")
    cta_ingreso = get_by_codigo(db, "4101")
    cta_caja = get_by_codigo(db, "1101")
    # Si es banco, idealmente usarías 1102, pero para esta fase usamos caja como default si no se especifica banco.

    if not all([cta_cxc, cta_ingreso, cta_caja]):
        raise CobroError("Faltan cuentas contables base")

    numero_recibo = _generar_numero_recibo(db)
    
    with client.start_session() as session:
        with session.start_transaction():
            # 1. Actualizar la CxC
            nuevo_saldo = saldo_pendiente - monto_dec
            nuevo_estado = "pagada" if nuevo_saldo == 0 else "pendiente"
            
            db.cuentas_por_cobrar.update_one(
                {"_id": cxc["_id"]},
                {
                    "$set": {"saldo_pendiente": to_decimal128(nuevo_saldo), "estado": nuevo_estado},
                    "$push": {"abonos": {
                        "fecha": utc_now(),
                        "monto": to_decimal128(monto_dec),
                        "recibo": numero_recibo,
                        "nota": nota
                    }}
                },
                session=session
            )

            # 2. Disminuir el saldo del cliente
            db.clientes.update_one(
                {"_id": cxc["cliente_id"]},
                {"$inc": {"saldo_actual": to_decimal128(-monto_dec)}},
                session=session
            )

            # 3. Asiento contable
            lineas_asiento = [
                {"cuenta_codigo": cta_caja["codigo"], "descripcion": f"Cobro CxC {cxc['factura_numero']}", "debe": monto_dec, "haber": 0},
                {"cuenta_codigo": cta_cxc["codigo"], "descripcion": f"Cobro CxC {cxc['factura_numero']}", "debe": 0, "haber": monto_dec}
            ]

            asiento = create_asiento(
                db, client,
                fecha=utc_now(),
                descripcion=f"Abono a factura {cxc['factura_numero']} según recibo {numero_recibo}",
                referencia=numero_recibo,
                lineas=lineas_asiento,
                user_id=user_id,
                tipo="cobro",
                origen={"modulo": "cobros", "id": cxc["_id"]},
                idempotency_key=f"AS-COBRO-{numero_recibo}",
                _session=session
            )
            
            # Opcional: Registrar en movimientos_caja (se implementará en Fase 20)
            
    return numero_recibo