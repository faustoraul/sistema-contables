from datetime import datetime, timezone
from bson import ObjectId

ACCIONES = (
    "login", "logout", "crear", "editar", "eliminar", "desactivar",
    "activar", "confirmar", "anular", "revertir", "cobro", "pago",
    "ajuste", "cierre_caja", "apertura_caja", "cambio_permisos",
)

MODULOS = (
    "auth", "usuarios", "empresa", "contabilidad", "clientes",
    "proveedores", "inventario", "facturacion", "compras", "cobros",
    "pagos", "caja", "pos", "reportes",
)


def make_auditoria_document(
    *, usuario_id, usuario_username, accion, modulo, registro_id=None,
    descripcion="", ip="", user_agent="", datos_extra=None
) -> dict:
    return {
        "fecha": datetime.now(timezone.utc),
        "usuario_id": usuario_id,
        "usuario_username": usuario_username,
        "accion": accion,
        "modulo": modulo,
        "registro_id": registro_id,
        "descripcion": descripcion,
        "ip": ip,
        "user_agent": user_agent[:300] if user_agent else "",
        "datos_extra": datos_extra or {},
    }