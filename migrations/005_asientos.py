"""Crea las colecciones asientos, periodos y counters con validadores e índices."""

VERSION = "005"
DESCRIPTION = "Crea asientos, periodos y counters con validadores e índices"


ASIENTOS_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "numero", "fecha", "descripcion", "tipo", "estado",
            "lineas", "total_debe", "total_haber", "periodo_id",
            "created_at", "created_by",
        ],
        "properties": {
            "numero": {"bsonType": "string", "minLength": 8},
            "fecha": {"bsonType": "date"},
            "descripcion": {"bsonType": "string", "minLength": 1},
            "referencia": {"bsonType": "string"},
            "tipo": {
                "enum": [
                    "manual", "apertura", "factura", "compra", "pago",
                    "cobro", "ajuste", "cierre", "reversion",
                ]
            },
            "estado": {"enum": ["confirmado", "revertido"]},
            "lineas": {
                "bsonType": "array",
                "minItems": 2,
                "items": {
                    "bsonType": "object",
                    "required": ["cuenta_id", "cuenta_codigo", "debe", "haber"],
                    "properties": {
                        "cuenta_id": {"bsonType": "objectId"},
                        "cuenta_codigo": {"bsonType": "string"},
                        "cuenta_nombre": {"bsonType": "string"},
                        "descripcion": {"bsonType": "string"},
                        "debe": {"bsonType": "decimal"},
                        "haber": {"bsonType": "decimal"},
                    },
                },
            },
            "total_debe": {"bsonType": "decimal"},
            "total_haber": {"bsonType": "decimal"},
            "idempotency_key": {"bsonType": ["string", "null"]},
            "periodo_id": {"bsonType": "objectId"},
            "created_at": {"bsonType": "date"},
            "created_by": {"bsonType": "objectId"},
            "confirmed_at": {"bsonType": ["date", "null"]},
            "confirmed_by": {"bsonType": ["objectId", "null"]},
            "reversal_of": {"bsonType": ["objectId", "null"]},
            "reversed_by": {"bsonType": ["objectId", "null"]},
        },
    }
}


PERIODOS_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["anio", "mes", "estado", "opened_at"],
        "properties": {
            "anio": {"bsonType": "int", "minimum": 2000, "maximum": 2100},
            "mes": {"bsonType": "int", "minimum": 1, "maximum": 12},
            "estado": {"enum": ["abierto", "cerrado", "bloqueado"]},
            "opened_at": {"bsonType": "date"},
            "closed_at": {"bsonType": ["date", "null"]},
            "closed_by": {"bsonType": ["objectId", "null"]},
            "reopened_at": {"bsonType": ["date", "null"]},
            "notes": {"bsonType": "string"},
        },
    }
}


def _ensure(db, name, validator, logger):
    if name not in db.list_collection_names():
        db.create_collection(
            name, validator=validator,
            validationLevel="strict", validationAction="error",
        )
        logger.info("Colección %s creada", name)
    else:
        db.command(
            "collMod", name, validator=validator,
            validationLevel="strict", validationAction="error",
        )
        logger.info("Validador de %s actualizado", name)


def up(db, logger):
    _ensure(db, "asientos", ASIENTOS_VALIDATOR, logger)
    _ensure(db, "periodos", PERIODOS_VALIDATOR, logger)

    if "counters" not in db.list_collection_names():
        db.create_collection("counters")
        logger.info("Colección counters creada")

    db.asientos.create_index("numero", unique=True, name="uniq_numero")
    db.asientos.create_index(
        "idempotency_key", unique=True, sparse=True, name="uniq_idem"
    )
    db.asientos.create_index("fecha", name="idx_fecha")
    db.asientos.create_index("periodo_id", name="idx_periodo")
    db.asientos.create_index("estado", name="idx_estado")
    db.asientos.create_index("lineas.cuenta_codigo", name="idx_linea_cuenta")
    db.asientos.create_index("referencia", name="idx_referencia")

    db.periodos.create_index(
        [("anio", 1), ("mes", 1)], unique=True, name="uniq_anio_mes"
    )

    logger.info("Índices de asientos y periodos creados")


def down(db, logger):
    for name in ("asientos", "periodos", "counters"):
        if name in db.list_collection_names():
            db[name].drop()
            logger.info("Colección %s eliminada", name)