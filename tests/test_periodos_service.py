import pytest

from app.services.periodos_service import (
    PeriodoError,
    cerrar_periodo,
    get_or_create_open_periodo,
    reabrir_periodo,
    validar_periodo_abierto,
)


def test_auto_create_open(db):
    p = get_or_create_open_periodo(db, 2026, 3)
    assert p["estado"] == "abierto"
    assert p["anio"] == 2026
    assert p["mes"] == 3


def test_idempotent(db):
    p1 = get_or_create_open_periodo(db, 2026, 3)
    p2 = get_or_create_open_periodo(db, 2026, 3)
    assert p1["_id"] == p2["_id"]


def test_close_and_block(db):
    get_or_create_open_periodo(db, 2026, 3)
    cerrar_periodo(db, 2026, 3, user_id="000000000000000000000000")
    p = db.periodos.find_one({"anio": 2026, "mes": 3})
    assert p["estado"] == "cerrado"
    with pytest.raises(PeriodoError):
        validar_periodo_abierto(p)


def test_reopen(db):
    get_or_create_open_periodo(db, 2026, 3)
    cerrar_periodo(db, 2026, 3, user_id="000000000000000000000000")
    reabrir_periodo(db, 2026, 3, user_id="000000000000000000000000")
    p = db.periodos.find_one({"anio": 2026, "mes": 3})
    assert p["estado"] == "abierto"


def test_invalid_month(db):
    with pytest.raises(PeriodoError):
        get_or_create_open_periodo(db, 2026, 13)