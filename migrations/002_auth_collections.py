"""Crea password_resets y login_attempts con índices y TTL."""

VERSION = "002"
DESCRIPTION = "Crea password_resets y login_attempts con índices y TTL"


def up(db, logger):
    if "password_resets" not in db.list_collection_names():
        db.create_collection("password_resets")
        logger.info("Colección password_resets creada")

    db.password_resets.create_index("token_hash", unique=True, name="uniq_token_hash")
    db.password_resets.create_index("user_id", name="idx_reset_user")
    db.password_resets.create_index("expires_at", name="idx_reset_expires")

    if "login_attempts" not in db.list_collection_names():
        db.create_collection("login_attempts")
        logger.info("Colección login_attempts creada")

    db.login_attempts.create_index(
        "created_at", expireAfterSeconds=86400, name="ttl_created_at"
    )
    db.login_attempts.create_index(
        [("identifier", 1), ("created_at", -1)], name="idx_identifier_time"
    )

    logger.info("Índices de password_resets y login_attempts creados")


def down(db, logger):
    for name in ("password_resets", "login_attempts"):
        if name in db.list_collection_names():
            db[name].drop()
            logger.info("Colección %s eliminada", name)