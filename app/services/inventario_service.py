from decimal import Decimal, ROUND_HALF_EVEN
from bson import ObjectId
from app.models.kardex import make_kardex_document
from app.utils.datetime_utils import utc_now
from app.utils.money import to_decimal, to_decimal128
from app.services import auditoria_service


class InventarioError(Exception):
    pass


def _oid(v): return v if isinstance(v, ObjectId) else ObjectId(str(v))


def registrar_movimiento(db, *, producto_id, tipo, cantidad, costo_unitario="0", referencia="", user_id):
    """Registra una Entrada o Salida (ajuste/entrada/salida)."""
    prod_id = _oid(producto_id)
    cant_dec = to_decimal(cantidad)
    costo_dec = to_decimal(costo_unitario)

    if cant_dec <= 0:
        raise InventarioError("La cantidad debe ser mayor a cero")
    if tipo in ["entrada", "ajuste_positivo"] and costo_dec < 0:
        raise InventarioError("El costo no puede ser negativo")

    user_oid = _oid(user_id)

    with db.client.start_session() as session:
        with session.start_transaction():
            prod = db.productos.find_one({"_id": prod_id}, session=session)
            if not prod:
                raise InventarioError("Producto no encontrado")
            if not prod.get("activo", True):
                raise InventarioError("El producto está inactivo")

            exist_act = to_decimal(prod.get("existencia", 0))
            costo_act = to_decimal(prod.get("costo_actual", 0))

            if tipo in ["salida", "ajuste_negativo"]:
                if cant_dec > exist_act:
                    raise InventarioError(f"Stock insuficiente. Disponible: {exist_act}, Solicitado: {cant_dec}")
                nueva_exist = exist_act - cant_dec
                nuevo_costo = costo_act
                costo_mov = costo_act
            else:
                nueva_exist = exist_act + cant_dec
                valor_actual = exist_act * costo_act
                valor_entrada = cant_dec * costo_dec
                nuevo_costo = (valor_actual + valor_entrada) / nueva_exist
                nuevo_costo = nuevo_costo.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)
                costo_mov = costo_dec

            db.productos.update_one(
                {"_id": prod_id},
                {"$set": {
                    "existencia": to_decimal128(nueva_exist),
                    "costo_actual": to_decimal128(nuevo_costo),
                    "updated_at": utc_now()
                }},
                session=session
            )

            k_doc = make_kardex_document(
                producto_id=prod_id, tipo=tipo, referencia=referencia,
                cantidad=to_decimal128(cant_dec),
                costo_unitario=to_decimal128(costo_mov),
                costo_total=to_decimal128(cant_dec * costo_mov),
                existencia_saldo=to_decimal128(nueva_exist),
                costo_promedio_saldo=to_decimal128(nuevo_costo),
                user_id=user_oid
            )
            db.kardex.insert_one(k_doc, session=session)

            # Auditoría del movimiento
            auditoria_service.registrar(
                db,
                usuario_id=user_id,
                usuario_username=str(user_id),
                accion="ajuste",
                modulo="inventario",
                registro_id=str(prod_id),
                descripcion=f"Movimiento {tipo} de {cant_dec} en {prod['nombre']}",
                session=session,
            )

            return k_doc


def get_kardex(db, producto_id):
    prod_id = _oid(producto_id)
    return list(db.kardex.find({"producto_id": prod_id}).sort("fecha", -1))