"""Numeración atómica con contadores en MongoDB."""

from pymongo import ReturnDocument


def next_numero_asiento(db, year: int, session=None) -> str:
    """Devuelve 'AS-YYYY-NNNNN'.

    SIEMPRE usa sesión=None para evitar conflictos de escritura dentro
    de transacciones. El incremento es atómico y no requiere rollback.
    """
    counter_id = f"asientos-{year}"
    result = db.counters.find_one_and_update(
        {"_id": counter_id},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
        session=None,  # <-- FORZAMOS SIN SESIÓN
    )
    seq = result["seq"]
    return f"AS-{year}-{seq:05d}"