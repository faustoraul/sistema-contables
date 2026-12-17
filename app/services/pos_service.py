from app.services.facturas_service import crear_borrador, confirmar_factura, FacturaError
from app.services.caja_service import obtener_turno_abierto
from app.utils.datetime_utils import utc_now

class POSError(Exception):
    pass

def procesar_venta_pos(db, client, *, cliente_id, lineas, user_id):
    # 1. Validar que haya caja abierta
    turno = obtener_turno_abierto(db)
    if not turno:
        raise POSError("No hay una caja abierta. Debe aperturar la caja antes de vender.")

    # 2. Crear la factura (Borrador)
    try:
        factura_id = crear_borrador(
            db,
            cliente_id=cliente_id,
            fecha=utc_now(),
            lineas_input=lineas,
            user_id=user_id,
            observaciones="Venta POS"
        )
    except FacturaError as e:
        raise POSError(f"Error al crear factura: {e}")

    # 3. Confirmar la factura inmediatamente (¡Aquí se generan los asientos!)
    try:
        confirmar_factura(db, client, factura_id, user_id=user_id)
    except FacturaError as e:
        raise POSError(f"Error al confirmar factura: {e}")

    # 4. Vincular la factura al turno de caja
    db.facturas.update_one(
        {"_id": factura_id},
        {"$set": {"turno_caja_id": turno["_id"]}}
    )

    return factura_id