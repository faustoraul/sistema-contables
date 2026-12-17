"""Corrige el índice uniq_idem para que no colisione con idempotency_key: null.

Usa partialFilterExpression en lugar de sparse=True. Sparse solo excluye
documentos donde el campo NO existe; los documentos con valor null sí se
indexan y colisionan entre sí. Partial filter por $type: "string" excluye
explícitamente los null.
"""

VERSION = "006"
DESCRIPTION = "Corrige uniq_idem usando partialFilterExpression en lugar de sparse"


def up(db, logger):
    existentes = [ix["name"] for ix in db.asientos.list_indexes()]
    if "uniq_idem" in existentes:
        db.asientos.drop_index("uniq_idem")
        logger.info("Índice uniq_idem antiguo eliminado")

    db.asientos.create_index(
        "idempotency_key",
        unique=True,
        partialFilterExpression={"idempotency_key": {"$type": "string"}},
        name="uniq_idem",
    )
    logger.info("Índice uniq_idem recreado con partialFilterExpression")


def down(db, logger):
    existentes = [ix["name"] for ix in db.asientos.list_indexes()]
    if "uniq_idem" in existentes:
        db.asientos.drop_index("uniq_idem")
        logger.info("Índice uniq_idem eliminado")


# Algunos runners leen `logger` del módulo; asegúrate de que exista
import logging

logger = logging.getLogger(__name__)