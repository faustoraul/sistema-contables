"""Crea colecciones users, roles y schema_migrations con validadores e índices."""

VERSION = "001"
DESCRIPTION = "Crea users, roles y schema_migrations con validadores e índices"


USERS_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "username",
            "email",
            "password_hash",
            "full_name",
            "role_id",
            "active",
            "session_version",
            "created_at",
            "updated_at",
        ],
        "properties": {
            "_id": {"bsonType": "objectId"},
            "username": {"bsonType": "string", "minLength": 3, "maxLength": 40},
            "email": {"bsonType": "string", "minLength": 3, "maxLength": 120},
            "password_hash": {"bsonType": "string", "minLength": 10},
            "full_name": {"bsonType": "string", "minLength": 1, "maxLength": 120},
            "role_id": {"bsonType": "objectId"},
            "active": {"bsonType": "bool"},
            "session_version": {"bsonType": "int", "minimum": 1},
            "failed_login_attempts": {"bsonType": "int", "minimum": 0},
            "locked_until": {"bsonType": ["date", "null"]},
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
            "password_changed_at": {"bsonType": ["date", "null"]},
            "created_by": {"bsonType": ["objectId", "null"]},
        },
    }
}


ROLES_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "code",
            "name",
            "permissions",
            "system",
            "created_at",
            "updated_at",
        ],
        "properties": {
            "_id": {"bsonType": "objectId"},
            "code": {"bsonType": "string", "minLength": 2, "maxLength": 40},
            "name": {"bsonType": "string", "minLength": 1, "maxLength": 80},
            "description": {"bsonType": "string", "maxLength": 500},
            "permissions": {
                "bsonType": "array",
                "items": {"bsonType": "string"},
            },
            "system": {"bsonType": "bool"},
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
        },
    }
}


def _ensure_collection(db, name, validator, logger):
    if name not in db.list_collection_names():
        db.create_collection(
            name,
            validator=validator,
            validationLevel="strict",
            validationAction="error",
        )
        logger.info("Colección %s creada con validador", name)
    else:
        db.command(
            "collMod",
            name,
            validator=validator,
            validationLevel="strict",
            validationAction="error",
        )
        logger.info("Validador de %s actualizado", name)


def up(db, logger):
    if "schema_migrations" not in db.list_collection_names():
        db.create_collection("schema_migrations")
        logger.info("Colección schema_migrations creada")

    _ensure_collection(db, "users", USERS_VALIDATOR, logger)
    _ensure_collection(db, "roles", ROLES_VALIDATOR, logger)

    db.users.create_index("username", unique=True, name="uniq_username")
    db.users.create_index("email", unique=True, name="uniq_email")
    db.users.create_index("role_id", name="idx_role_id")
    db.users.create_index("active", name="idx_active")

    db.roles.create_index("code", unique=True, name="uniq_role_code")

    logger.info("Índices de users y roles creados/verificados")


def down(db, logger):
    for name in ("users", "roles"):
        if name in db.list_collection_names():
            db[name].drop()
            logger.info("Colección %s eliminada", name)