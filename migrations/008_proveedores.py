VERSION = "008"
DESCRIPTION = "Crea la colección proveedores con validadores e índices"

PROVEEDORES_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["nombre", "saldo_actual", "activo", "created_at", "updated_at"],
        "properties": {
            "nombre": {"bsonType": "string", "minLength": 1, "maxLength": 150},
            "identificacion": {"bsonType": "string", "maxLength": 20},
            "email": {"bsonType": "string", "maxLength": 120},
            "telefono": {"bsonType": "string", "maxLength": 30},
            "direccion": {"bsonType": "string", "maxLength": 200},
            "saldo_actual": {"bsonType": "decimal"},
            "activo": {"bsonType": "bool"},
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
            "created_by": {"bsonType": "objectId"},
        },
    }
}

def up(db, logger):
    if "proveedores" not in db.list_collection_names():
        db.create_collection("proveedores", validator=PROVEEDORES_VALIDATOR)
        logger.info("Colección proveedores creada")
    db.proveedores.create_index(
        "identificacion", unique=True,
        partialFilterExpression={"identificacion": {"$type": "string", "$gt": ""}},
        name="uniq_prov_identificacion",
    )
    db.proveedores.create_index("nombre", name="idx_prov_nombre")
    db.proveedores.create_index("activo", name="idx_prov_activo")
    logger.info("Índices de proveedores creados")

def down(db, logger):
    if "proveedores" in db.list_collection_names():
        db.proveedores.drop()