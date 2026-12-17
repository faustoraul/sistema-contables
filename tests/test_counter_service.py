from app.services.counter_service import next_numero_asiento


def test_sequential_numbering(db):
    n1 = next_numero_asiento(db, 2026)
    n2 = next_numero_asiento(db, 2026)
    n3 = next_numero_asiento(db, 2026)
    assert n1 == "AS-2026-00001"
    assert n2 == "AS-2026-00002"
    assert n3 == "AS-2026-00003"


def test_year_rollover(db):
    assert next_numero_asiento(db, 2025) == "AS-2025-00001"
    assert next_numero_asiento(db, 2026) == "AS-2026-00001"
    assert next_numero_asiento(db, 2025) == "AS-2025-00002"