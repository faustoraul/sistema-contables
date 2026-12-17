VERSION = "012"
DESCRIPTION = "Crea la colección turnos_caja"

VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["estado", "fecha_apertura", "usuario_apertura_id", "fondo_inicial"],
        "properties": {
            "estado": {"enum": ["abierto", "cerrado"]},
            "fecha_apertura": {"bsonType": "date"},
            "fecha_cierre": {"bsonType": ["date", "null"]},
            "usuario_apertura_id": {"bsonType": "objectId"},
            "usuario_cierre_id": {"bsonType": ["objectId", "null"]},
            "fondo_inicial": {"bsonType": "decimal"},
            "efectivo_esperado": {"bsonType": "decimal"},
            "efectivo_contado": {"bsonType": ["decimal", "null"]},
            "diferencia": {"bsonType": ["decimal", "null"]},
            "notas": {"bsonType": "string"}
        }
    }
}

def up(db, logger):
    if "turnos_caja" not in db.list_collection_names():
        db.create_collection("turnos_caja", validator=VALIDATOR)
        logger.info("Colección turnos_caja creada")
    
    # Solo puede haber un turno abierto a la vez
    db.turnos_caja.create_index(
        "estado", 
        unique=True, 
        partialFilterExpression={"estado": "abierto"},
        name="uniq_turno_abierto"
    )

def down(db, logger):
    if "turnos_caja" in db.list_collection_names():
        db.turnos_caja.drop()