from datetime import datetime, timezone
from bson import ObjectId
from decimal import Decimal
from app.services.cuentas_service import get_by_codigo
from app.services.asientos_service import create_asiento
from app.utils.money import quantize_2, to_decimal, to_decimal128
from app.utils.datetime_utils import utc_now
from app.services import auditoria_service


class CajaError(Exception):
    pass


def _oid(v): 
    return v if isinstance(v, ObjectId) else ObjectId(str(v))


def obtener_turno_abierto(db):
    return db.turnos_caja.find_one({"estado": "abierto"})


def listar_turnos(db):
    return list(db.turnos_caja.find().sort("fecha_apertura", -1))


def aperturar_caja(db, *, fondo_inicial, user_id, notas=""):
    if obtener_turno_abierto(db):
        raise CajaError("Ya existe un turno de caja abierto. Debe cerrarlo primero.")

    fondo_dec = quantize_2(fondo_inicial)
    if fondo_dec <= 0:
        raise CajaError("El fondo inicial debe ser mayor a cero")

    doc = {
        "estado": "abierto",
        "fecha_apertura": utc_now(),
        "fecha_cierre": None,
        "usuario_apertura_id": _oid(user_id),
        "usuario_cierre_id": None,
        "fondo_inicial": to_decimal128(fondo_dec),
        "efectivo_esperado": to_decimal128(fondo_dec),
        "efectivo_contado": None,
        "diferencia": None,
        "notas": notas
    }
    res = db.turnos_caja.insert_one(doc)

    # Auditar apertura
    auditoria_service.registrar(
        db,
        usuario_id=user_id,
        usuario_username=str(user_id),
        accion="apertura_caja",
        modulo="caja",
        registro_id=str(res.inserted_id),
        descripcion=f"Apertura de caja con fondo RD$ {fondo_dec}",
    )
    return res.inserted_id


def cerrar_caja(db, client, turno_id, *, efectivo_contado, user_id, notas=""):
    turno = db.turnos_caja.find_one({"_id": _oid(turno_id)})
    if not turno or turno["estado"] != "abierto":
        raise CajaError("Turno de caja no encontrado o ya está cerrado")

    contado_dec = quantize_2(efectivo_contado)
    if contado_dec < 0:
        raise CajaError("El efectivo contado no puede ser negativo")

    # Calcular esperado con las ventas en efectivo del turno
    ventas = db.facturas.find({
        "fecha": {"$gte": turno["fecha_apertura"]},
        "estado": "confirmada",
        "condicion_pago": "contado"
    })

    ventas_efectivo = Decimal("0")
    for v in ventas:
        ventas_efectivo += v["total"].to_decimal()

    esperado_dec = turno["fondo_inicial"].to_decimal() + ventas_efectivo
    diferencia = contado_dec - esperado_dec

    with client.start_session() as session:
        with session.start_transaction():
            if diferencia != 0:
                cta_gasto = get_by_codigo(db, "6101")
                cta_ingreso = get_by_codigo(db, "4101")
                cta_caja = get_by_codigo(db, "1101")
                if not all([cta_gasto, cta_ingreso, cta_caja]):
                    raise CajaError("Faltan cuentas contables")

                lineas = []
                if diferencia < 0:
                    lineas.append({"cuenta_codigo": cta_gasto["codigo"], "descripcion": "Faltante de caja", "debe": abs(diferencia), "haber": 0})
                    lineas.append({"cuenta_codigo": cta_caja["codigo"], "descripcion": "Faltante de caja", "debe": 0, "haber": abs(diferencia)})
                else:
                    lineas.append({"cuenta_codigo": cta_caja["codigo"], "descripcion": "Sobrante de caja", "debe": diferencia, "haber": 0})
                    lineas.append({"cuenta_codigo": cta_ingreso["codigo"], "descripcion": "Sobrante de caja", "debe": 0, "haber": diferencia})

                create_asiento(
                    db, client, fecha=utc_now(),
                    descripcion=f"Ajuste por cierre de caja (Turno {turno_id})",
                    referencia=f"CAJA-{turno_id}",
                    lineas=lineas, user_id=user_id, tipo="ajuste",
                    origen={"modulo": "caja", "id": turno_id},
                    _session=session
                )

            db.turnos_caja.update_one(
                {"_id": turno["_id"]},
                {"$set": {
                    "estado": "cerrado",
                    "fecha_cierre": utc_now(),
                    "usuario_cierre_id": _oid(user_id),
                    "efectivo_esperado": to_decimal128(esperado_dec),
                    "efectivo_contado": to_decimal128(contado_dec),
                    "diferencia": to_decimal128(diferencia),
                    "notas": notas
                }},
                session=session
            )

            # Auditoría del cierre
            auditoria_service.registrar(
                db,
                usuario_id=user_id,
                usuario_username=str(user_id),
                accion="cierre_caja",
                modulo="caja",
                registro_id=str(turno["_id"]),
                descripcion=f"Cierre de caja. Diferencia: RD$ {diferencia}",
                session=session,
            )

    return diferencia