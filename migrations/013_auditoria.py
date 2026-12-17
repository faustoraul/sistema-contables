VERSION = "013"
DESCRIPTION = "Crea la colección auditoria con índices"

VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["fecha", "usuario_id", "usuario_username", "accion", "modulo", "descripcion"],
        "properties": {
            "fecha": {"bsonType": "date"},
            "usuario_id": {"bsonType": "objectId"},
            "usuario_username": {"bsonType": "string"},
            "accion": {"enum": [
                "login", "logout", "crear", "editar", "eliminar",
                "desactivar", "activar", "confirmar", "anular", "revertir",
                "cobro", "pago", "ajuste", "cierre_caja", "apertura_caja",
                "cambio_permisos",
            ]},
            "modulo": {"enum": [
                "auth", "usuarios", "empresa", "contabilidad", "clientes",
                "proveedores", "inventario", "facturacion", "compras",
                "cobros", "pagos", "caja", "pos", "reportes",
            ]},
            "registro_id": {"bsonType": ["string", "null"]},
            "descripcion": {"bsonType": "string"},
            "ip": {"bsonType": "string"},
            "user_agent": {"bsonType": "string"},
            "datos_extra": {"bsonType": "object"},
        },
    }
}


def up(db, logger):
    if "auditoria" not in db.list_collection_names():
        db.create_collection("auditoria", validator=VALIDATOR)
        logger.info("Colección auditoria creada")
    db.auditoria.create_index("fecha", name="idx_auditoria_fecha")
    db.auditoria.create_index("usuario_id", name="idx_auditoria_usuario")
    db.auditoria.create_index("modulo", name="idx_auditoria_modulo")
    db.auditoria.create_index("accion", name="idx_auditoria_accion")
    logger.info("Índices de auditoria creados")


def down(db, logger):
    if "auditoria" in db.list_collection_names():
        db.auditoria.drop()
        logger.info("Colección auditoria eliminada")