VERSION = "010"
DESCRIPTION = "Crea la colección facturas"

VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["numero", "cliente_id", "fecha", "estado", "lineas", "total"],
        "properties": {
            "numero": {"bsonType": "string"},
            "cliente_id": {"bsonType": "objectId"},
            "fecha": {"bsonType": "date"},
            "estado": {"enum": ["borrador", "confirmada", "anulada"]},
            "lineas": {"bsonType": "array", "minItems": 1},
            "subtotal": {"bsonType": "decimal"},
            "descuento_total": {"bsonType": "decimal"},
            "itbis_total": {"bsonType": "decimal"},
            "total": {"bsonType": "decimal"},
        }
    }
}

def up(db, logger):
    if "facturas" not in db.list_collection_names():
        db.create_collection("facturas", validator=VALIDATOR)
        logger.info("Colección facturas creada")
    db.facturas.create_index("numero", unique=True, name="uniq_factura_num")
    db.facturas.create_index("cliente_id", name="idx_factura_cli")
    db.facturas.create_index("fecha", name="idx_factura_fecha")

def down(db, logger):
    if "facturas" in db.list_collection_names():
        db.facturas.drop()