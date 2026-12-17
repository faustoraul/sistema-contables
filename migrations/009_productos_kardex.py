VERSION = "009"
DESCRIPTION = "Crea productos y kardex con validadores e índices"

PRODUCTOS_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["sku", "nombre", "categoria_id", "precio_venta", "existencia", "costo_actual", "activo"],
        "properties": {
            "sku": {"bsonType": "string"},
            "nombre": {"bsonType": "string"},
            "categoria_id": {"bsonType": "objectId"},
            "precio_venta": {"bsonType": "decimal"},
            "existencia": {"bsonType": "decimal"},
            "costo_actual": {"bsonType": "decimal"},
            "minimo": {"bsonType": "decimal"},
            "codigo_barras": {"bsonType": "string"},
            "activo": {"bsonType": "bool"},
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"}
        }
    }
}

KARDEX_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["producto_id", "tipo", "cantidad", "existencia_saldo", "fecha"],
        "properties": {
            "producto_id": {"bsonType": "objectId"},
            "fecha": {"bsonType": "date"},
            "tipo": {"enum": ["entrada", "salida", "ajuste_positivo", "ajuste_negativo", "venta", "compra"]},
            "referencia": {"bsonType": "string"},
            "cantidad": {"bsonType": "decimal"},
            "costo_unitario": {"bsonType": "decimal"},
            "costo_total": {"bsonType": "decimal"},
            "existencia_saldo": {"bsonType": "decimal"},
            "costo_promedio_saldo": {"bsonType": "decimal"},
            "created_by": {"bsonType": ["objectId", "null"]}
        }
    }
}

def up(db, logger):
    if "productos" not in db.list_collection_names():
        db.create_collection("productos", validator=PRODUCTOS_VALIDATOR)
        logger.info("Colección productos creada")
    
    if "kardex" not in db.list_collection_names():
        db.create_collection("kardex", validator=KARDEX_VALIDATOR)
        logger.info("Colección kardex creada")

    db.productos.create_index("sku", unique=True, name="uniq_sku")
    db.productos.create_index("codigo_barras", sparse=True, name="idx_barras")
    db.productos.create_index("nombre", name="idx_prod_nombre")
    
    db.kardex.create_index("producto_id", name="idx_kardex_prod")
    db.kardex.create_index("fecha", name="idx_kardex_fecha")

def down(db, logger):
    for n in ("productos", "kardex"):
        if n in db.list_collection_names():
            db[n].drop()