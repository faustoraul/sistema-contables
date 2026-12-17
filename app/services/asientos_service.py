"""Servicios de asientos contables con partida doble."""

from bson import ObjectId
from bson.decimal128 import Decimal128
from datetime import datetime, timezone

from app.models.asiento import TIPOS_ASIENTO, make_asiento_document
from app.models.periodo import make_periodo_document
from app.services.counter_service import next_numero_asiento
from app.utils.datetime_utils import utc_now
from app.utils.money import quantize_2, to_decimal, to_decimal128
from app.services import auditoria_service


class AsientoError(Exception):
    """Error de negocio en asientos."""


def _oid(value) -> ObjectId:
    return value if isinstance(value, ObjectId) else ObjectId(str(value))


def _normalizar_lineas(db, lineas: list[dict]) -> list[dict]:
    resultado = []
    for raw in lineas:
        codigo = (raw.get("cuenta_codigo") or "").strip()
        debe = quantize_2(raw.get("debe") or 0)
        haber = quantize_2(raw.get("haber") or 0)
        descripcion = (raw.get("descripcion") or "").strip()

        if not codigo and debe == 0 and haber == 0:
            continue

        if not codigo:
            raise AsientoError("Cada línea debe tener una cuenta")
        if (debe > 0 and haber > 0) or (debe == 0 and haber == 0):
            raise AsientoError(
                f"La línea de la cuenta {codigo} debe tener debe>0 o haber>0 (no ambos)"
            )

        cuenta = db.cuentas.find_one({"codigo": codigo})
        if cuenta is None:
            raise AsientoError(f"La cuenta {codigo} no existe")
        if not cuenta.get("activa", False):
            raise AsientoError(f"La cuenta {codigo} está inactiva")

        resultado.append({
            "cuenta_id": cuenta["_id"],
            "cuenta_codigo": cuenta["codigo"],
            "cuenta_nombre": cuenta["nombre"],
            "descripcion": descripcion,
            "debe": to_decimal128(debe),
            "haber": to_decimal128(haber),
        })

    if len(resultado) < 2:
        raise AsientoError("El asiento debe tener al menos 2 líneas con importe")
    return resultado


def _validar_cuadre(lineas: list[dict]) -> tuple[Decimal128, Decimal128]:
    total_debe = sum((to_decimal(l["debe"]) for l in lineas), to_decimal(0))
    total_haber = sum((to_decimal(l["haber"]) for l in lineas), to_decimal(0))
    if total_debe != total_haber:
        raise AsientoError(f"Asiento descuadrado: debe={total_debe} haber={total_haber}")
    if total_debe == 0:
        raise AsientoError("El asiento no puede tener importes en cero")
    return to_decimal128(total_debe), to_decimal128(total_haber)


def _obtener_o_crear_periodo(db, anio: int, mes: int):
    periodo = db.periodos.find_one({"anio": anio, "mes": mes})
    if periodo is not None:
        return periodo

    doc = make_periodo_document(anio, mes)
    try:
        res = db.periodos.insert_one(doc)
        doc["_id"] = res.inserted_id
        return doc
    except Exception:
        return db.periodos.find_one({"anio": anio, "mes": mes})


def create_asiento(
    db, client, *,
    fecha, descripcion: str, referencia: str = "",
    lineas: list[dict], user_id, tipo: str = "manual",
    origen: dict | None = None, idempotency_key: str | None = None,
    _session=None,
):
    """Crea un asiento confirmado. Sin transacción explícita (usa operaciones atómicas)."""
    if tipo not in TIPOS_ASIENTO:
        raise AsientoError(f"Tipo de asiento inválido: {tipo!r}")
    if not isinstance(fecha, datetime):
        raise AsientoError("La fecha es obligatoria")
    descripcion = (descripcion or "").strip()
    if not descripcion:
        raise AsientoError("La descripción es obligatoria")

    lineas_ok = _normalizar_lineas(db, lineas)
    total_debe, total_haber = _validar_cuadre(lineas_ok)

    if idempotency_key:
        existente = db.asientos.find_one({"idempotency_key": idempotency_key})
        if existente is not None:
            return existente

    periodo = _obtener_o_crear_periodo(db, fecha.year, fecha.month)
    if periodo is None:
        raise AsientoError("No se pudo obtener ni crear el período contable")

    if periodo["estado"] == "cerrado":
        raise AsientoError(f"El período {fecha.year}-{fecha.month:02d} está cerrado")
    if periodo["estado"] == "bloqueado":
        raise AsientoError(f"El período {fecha.year}-{fecha.month:02d} está bloqueado")

    numero = next_numero_asiento(db, fecha.year)

    doc = make_asiento_document(
        numero=numero,
        fecha=fecha,
        descripcion=descripcion,
        referencia=referencia,
        tipo=tipo,
        lineas=lineas_ok,
        total_debe=total_debe,
        total_haber=total_haber,
        periodo_id=periodo["_id"],
        user_id=_oid(user_id),
        idempotency_key=idempotency_key,
        origen=origen,
    )

    try:
        result = db.asientos.insert_one(doc)
        doc["_id"] = result.inserted_id
    except Exception as e:
        raise AsientoError(f"Error al insertar asiento: {str(e)}")

    auditoria_service.registrar(
        db,
        usuario_id=user_id,
        usuario_username=str(user_id),
        accion="crear",
        modulo="contabilidad",
        registro_id=str(doc["_id"]),
        descripcion=f"Asiento {doc['numero']} creado",
    )
    return doc


def reverse_asiento(db, client, asiento_id, *, user_id, motivo: str):
    original = get_by_id(db, asiento_id)
    if original is None:
        raise AsientoError("Asiento no encontrado")
    if original["estado"] == "revertido":
        raise AsientoError("El asiento ya fue revertido")
    motivo = (motivo or "").strip()
    if not motivo:
        raise AsientoError("El motivo de la reversión es obligatorio")

    lineas_invertidas = [
        {
            "cuenta_codigo": l["cuenta_codigo"],
            "descripcion": f"Reversión: {l['descripcion']}".strip(": ").strip(),
            "debe": to_decimal(l["haber"]),
            "haber": to_decimal(l["debe"]),
        }
        for l in original["lineas"]
    ]

    now = utc_now()
    periodo = _obtener_o_crear_periodo(db, now.year, now.month)
    if periodo is None:
        raise AsientoError("No se pudo obtener ni crear el período")
    if periodo["estado"] in ("cerrado", "bloqueado"):
        raise AsientoError(f"El período {now.year}-{now.month:02d} no está abierto")

    numero = next_numero_asiento(db, now.year)
    lineas_ok = _normalizar_lineas(db, lineas_invertidas)
    total_debe, total_haber = _validar_cuadre(lineas_ok)

    doc = {
        "numero": numero,
        "fecha": now,
        "descripcion": f"Reversión de {original['numero']}: {motivo}",
        "referencia": original["numero"],
        "tipo": "reversion",
        "origen": {"modulo": "asiento", "id": original["_id"]},
        "estado": "confirmado",
        "lineas": lineas_ok,
        "total_debe": total_debe,
        "total_haber": total_haber,
        "idempotency_key": None,
        "periodo_id": periodo["_id"],
        "created_at": now,
        "created_by": _oid(user_id),
        "confirmed_at": now,
        "confirmed_by": _oid(user_id),
        "reversal_of": original["_id"],
        "reversed_by": None,
    }
    result = db.asientos.insert_one(doc)
    nuevo_id = result.inserted_id
    doc["_id"] = nuevo_id

    db.asientos.update_one(
        {"_id": original["_id"]},
        {"$set": {"estado": "revertido", "reversed_by": nuevo_id}},
    )

    auditoria_service.registrar(
        db,
        usuario_id=user_id,
        usuario_username=str(user_id),
        accion="revertir",
        modulo="contabilidad",
        registro_id=str(nuevo_id),
        descripcion=f"Asiento {original['numero']} revertido",
    )
    return doc


def get_by_id(db, asiento_id):
    try:
        return db.asientos.find_one({"_id": _oid(asiento_id)})
    except Exception:
        return None


def listar_asientos(
    db,
    *,
    desde=None,
    hasta=None,
    cuenta_codigo: str | None = None,
    referencia: str | None = None,
    estado: str | None = None,
    limit: int = 200,
):
    filtro: dict = {}
    if desde or hasta:
        rango: dict = {}
        if desde:
            rango["$gte"] = desde
        if hasta:
            rango["$lte"] = hasta
        filtro["fecha"] = rango
    if cuenta_codigo:
        filtro["lineas.cuenta_codigo"] = cuenta_codigo
    if referencia:
        filtro["referencia"] = {"$regex": referencia, "$options": "i"}
    if estado:
        filtro["estado"] = estado
    return list(
        db.asientos.find(filtro).sort([("fecha", -1), ("numero", -1)]).limit(limit)
    )