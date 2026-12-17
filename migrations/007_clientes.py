"""Crea la colección clientes con validadores e índices."""

VERSION = "007"
DESCRIPTION = "Crea la colección clientes con validadores e índices"


CLIENTES_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "nombre", "limite_credito", "saldo_actual", "dias_credito",
            "activo", "created_at", "updated_at",
        ],
        "properties": {
            "nombre": {"bsonType": "string", "minLength": 1, "maxLength": 150},
            "identificacion": {"bsonType": "string", "maxLength": 20},
            "email": {"bsonType": "string", "maxLength": 120},
            "telefono": {"bsonType": "string", "maxLength": 30},
            "direccion": {"bsonType": "string", "maxLength": 200},
            "limite_credito": {"bsonType": "decimal"},
            "saldo_actual": {"bsonType": "decimal"},
            "dias_credito": {"bsonType": "int", "minimum": 0},
            "activo": {"bsonType": "bool"},
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
            "created_by": {"bsonType": "objectId"},
        },
    }
}


def up(db, logger):
    if "clientes" not in db.list_collection_names():
        db.create_collection(
            "clientes",
            validator=CLIENTES_VALIDATOR,
            validationLevel="strict",
            validationAction="error",
        )
        logger.info("Colección clientes creada")
    else:
        db.command(
            "collMod", "clientes",
            validator=CLIENTES_VALIDATOR,
            validationLevel="strict",
            validationAction="error",
        )
        logger.info("Validador de clientes actualizado")

    # Índice único parcial para identificaciones (evita duplicar RNC/Cédulas, pero permite vacíos)
    db.clientes.create_index(
        "identificacion",
        unique=True,
        partialFilterExpression={"identificacion": {"$type": "string", "$gt": ""}},
        name="uniq_identificacion",
    )
    db.clientes.create_index("nombre", name="idx_nombre")
    db.clientes.create_index("activo", name="idx_activo")

    logger.info("Índices de clientes creados")


def down(db, logger):
    if "clientes" in db.list_collection_names():
        db.clientes.drop()
        logger.info("Colección clientes eliminada")