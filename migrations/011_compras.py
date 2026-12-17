VERSION = "011"
DESCRIPTION = "Crea la colección compras"

VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["numero", "proveedor_id", "fecha", "estado", "lineas", "total"],
        "properties": {
            "numero": {"bsonType": "string"},
            "proveedor_id": {"bsonType": "objectId"},
            "fecha": {"bsonType": "date"},
            "estado": {"enum": ["borrador", "confirmada", "anulada"]},
            "lineas": {"bsonType": "array", "minItems": 1},
            "subtotal": {"bsonType": "decimal"},
            "itbis_total": {"bsonType": "decimal"},
            "total": {"bsonType": "decimal"},
        }
    }
}

def up(db, logger):
    if "compras" not in db.list_collection_names():
        db.create_collection("compras", validator=VALIDATOR)
        logger.info("Colección compras creada")
    db.compras.create_index("numero", unique=True, name="uniq_compra_num")

def down(db, logger):
    if "compras" in db.list_collection_names():
        db.compras.drop()