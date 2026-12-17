from datetime import datetime, timezone
from bson import ObjectId
from pymongo import ReturnDocument
from app.models.gasto import make_gasto_document
from app.services.cuentas_service import get_by_codigo
from app.services.asientos_service import create_asiento
from app.utils.money import quantize_2, to_decimal128
from app.utils.datetime_utils import utc_now

class GastoError(Exception):
    pass

def _oid(v): return v if isinstance(v, ObjectId) else ObjectId(str(v))

def _generar_numero_gasto(db):
    year = datetime.now(timezone.utc).year
    counter_id = f"gastos-{year}"
    res = db.counters.find_one_and_update(
        {"_id": counter_id}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"GAS-{year}-{res['seq']:05d}"

def listar_gastos(db):
    return list(db.gastos.find().sort("fecha", -1))

def registrar_gasto(db, client, *, fecha, cuenta_gasto_id, monto, concepto, medio_pago, user_id):
    monto_dec = quantize_2(monto)
    if monto_dec <= 0:
        raise GastoError("El monto debe ser mayor a cero")
    if not concepto or not concepto.strip():
        raise GastoError("El concepto es obligatorio")

    cta_gasto = db.cuentas.find_one({"_id": _oid(cuenta_gasto_id)})
    if not cta_gasto or not cta_gasto.get("activa"):
        raise GastoError("Cuenta de gasto inválida")

    # Determinar cuenta de crédito (Caja o Banco)
    cta_pago_codigo = "1101" if medio_pago == "caja" else "1102"
    cta_pago = get_by_codigo(db, cta_pago_codigo)
    
    if not cta_pago:
        raise GastoError(f"Falta la cuenta contable {cta_pago_codigo}")

    numero = _generar_numero_gasto(db)
    
    if not isinstance(fecha, datetime):
        fecha = datetime.combine(fecha, datetime.min.time()).replace(tzinfo=timezone.utc)

    with client.start_session() as session:
        with session.start_transaction():
            # Asiento Contable
            lineas_asiento = [
                {"cuenta_codigo": cta_gasto["codigo"], "descripcion": concepto, "debe": monto_dec, "haber": 0},
                {"cuenta_codigo": cta_pago["codigo"], "descripcion": concepto, "debe": 0, "haber": monto_dec}
            ]

            asiento = create_asiento(
                db, client,
                fecha=fecha,
                descripcion=f"Gasto: {concepto}",
                referencia=numero,
                lineas=lineas_asiento,
                user_id=user_id,
                tipo="pago",
                origen={"modulo": "gastos", "id": numero},
                idempotency_key=f"AS-GASTO-{numero}",
                _session=session
            )

            doc = make_gasto_document(
                numero=numero, fecha=fecha,
                cuenta_gasto_id=cta_gasto["_id"], cuenta_gasto_codigo=cta_gasto["codigo"], cuenta_gasto_nombre=cta_gasto["nombre"],
                monto=to_decimal128(monto_dec), concepto=concepto, medio_pago=medio_pago,
                user_id=_oid(user_id)
            )
            doc["asiento_id"] = asiento["_id"]
            db.gastos.insert_one(doc, session=session)

    return numero