"""Crea la colección cuentas con validador e índices."""

VERSION = "004"
DESCRIPTION = "Crea la colección cuentas con validador e índices"


CUENTAS_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "codigo", "nombre", "tipo", "naturaleza", "nivel", "activa",
            "created_at", "updated_at",
        ],
        "properties": {
            "_id": {"bsonType": "objectId"},
            "codigo": {"bsonType": "string", "minLength": 1, "maxLength": 20},
            "nombre": {"bsonType": "string", "minLength": 1, "maxLength": 120},
            "tipo": {
                "enum": [
                    "activo", "pasivo", "patrimonio",
                    "ingreso", "costo", "gasto",
                ]
            },
            "naturaleza": {"enum": ["deudora", "acreedora"]},
            "padre_id": {"bsonType": ["objectId", "null"]},
            "nivel": {"bsonType": "int", "minimum": 1},
            "activa": {"bsonType": "bool"},
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
        },
    }
}


def up(db, logger):
    if "cuentas" not in db.list_collection_names():
        db.create_collection(
            "cuentas",
            validator=CUENTAS_VALIDATOR,
            validationLevel="strict",
            validationAction="error",
        )
        logger.info("Colección cuentas creada")
    else:
        db.command(
            "collMod", "cuentas",
            validator=CUENTAS_VALIDATOR,
            validationLevel="strict",
            validationAction="error",
        )
        logger.info("Validador de cuentas actualizado")

    db.cuentas.create_index("codigo", unique=True, name="uniq_codigo")
    db.cuentas.create_index("tipo", name="idx_tipo")
    db.cuentas.create_index("naturaleza", name="idx_naturaleza")
    db.cuentas.create_index("padre_id", name="idx_padre")
    db.cuentas.create_index("activa", name="idx_activa")

    logger.info("Índices de cuentas creados")


def down(db, logger):
    if "cuentas" in db.list_collection_names():
        db.cuentas.drop()
        logger.info("Colección cuentas eliminada")