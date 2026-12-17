from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.services import asientos_service
from app.services.balance_service import (
    BalanceError,
    get_balance_comprobacion,
)
from app.services.cuentas_service import create_cuenta
from app.services.role_service import get_role_by_code, seed_system_roles
from app.services.user_service import create_user


@pytest.fixture()
def setup(db):
    seed_system_roles(db)
    role = get_role_by_code(db, "admin")
    uid = create_user(
        db,
        username="admin",
        email="admin@example.com",
        password="longenoughpass",
        full_name="Admin",
        role_id=role["_id"],
    )
    create_cuenta(db, codigo="1", nombre="Activo", tipo="activo")
    create_cuenta(
        db, codigo="11", nombre="Activo Corriente", tipo="activo",
        padre_codigo="1",
    )
    create_cuenta(
        db, codigo="1101", nombre="Caja", tipo="activo", padre_codigo="11"
    )
    create_cuenta(db, codigo="4", nombre="Ingresos", tipo="ingreso")
    create_cuenta(
        db, codigo="41", nombre="Ventas", tipo="ingreso", padre_codigo="4"
    )
    create_cuenta(db, codigo="6", nombre="Gastos", tipo="gasto")
    create_cuenta(
        db, codigo="61", nombre="Gastos Op.", tipo="gasto", padre_codigo="6"
    )
    return uid


def _asiento(db, uid, *, fecha, debe_cuenta, haber_cuenta, monto):
    return asientos_service.create_asiento(
        db,
        db.client,
        fecha=fecha,
        descripcion="Test",
        lineas=[
            {"cuenta_codigo": debe_cuenta, "debe": Decimal(monto),
             "haber": Decimal("0")},
            {"cuenta_codigo": haber_cuenta, "debe": Decimal("0"),
             "haber": Decimal(monto)},
        ],
        user_id=uid,
    )


def test_fecha_desde_posterior(db, setup):
    with pytest.raises(BalanceError):
        get_balance_comprobacion(
            db, desde="2026-03-31", hasta="2026-03-01"
        )


def test_balance_vacio(db, setup):
    result = get_balance_comprobacion(
        db, desde="2026-03-01", hasta="2026-03-31"
    )
    assert result["resultados"] == []
    assert result["totales"]["debe"] == Decimal("0")
    assert result["cuadrado_final"] is True


def test_balance_con_movimientos_cuadra(db, setup):
    fecha = datetime(2026, 3, 1, tzinfo=timezone.utc)
    _asiento(db, setup, fecha=fecha, debe_cuenta="1101",
             haber_cuenta="41", monto="1000")
    _asiento(db, setup, fecha=fecha, debe_cuenta="61",
             haber_cuenta="1101", monto="200")

    result = get_balance_comprobacion(
        db, desde="2026-03-01", hasta="2026-03-31"
    )
    assert result["cuadrado_movimientos"] is True
    assert result["cuadrado_final"] is True
    assert result["totales"]["debe"] == Decimal("1200")
    assert result["totales"]["haber"] == Decimal("1200")

    # Caja: +1000 -200 = 800
    caja = next(r for r in result["resultados"] if r["cuenta"]["codigo"] == "1101")
    assert caja["final_deudor"] == Decimal("800")

    # Ventas: +1000 (acreedora)
    ventas = next(r for r in result["resultados"] if r["cuenta"]["codigo"] == "41")
    assert ventas["final_acreedor"] == Decimal("1000")

    # Gastos: +200 (deudora)
    gastos = next(r for r in result["resultados"] if r["cuenta"]["codigo"] == "61")
    assert gastos["final_deudor"] == Decimal("200")


def test_balance_salto_temporal(db, setup):
    # Año anterior
    _asiento(db, setup, fecha=datetime(2025, 12, 15, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="500")
    # Año actual
    _asiento(db, setup, fecha=datetime(2026, 3, 1, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="300")

    result = get_balance_comprobacion(
        db, desde="2026-01-01", hasta="2026-03-31"
    )

    # Saldo inicial debe ser 500
    assert result["totales"]["inicial_deudor"] == Decimal("500")
    assert result["totales"]["inicial_acreedor"] == Decimal("500")
    assert result["cuadrado_inicial"] is True

    # Movimientos del rango
    assert result["totales"]["debe"] == Decimal("300")
    assert result["totales"]["haber"] == Decimal("300")
    assert result["cuadrado_movimientos"] is True

    # Saldo final debe ser 800
    caja = next(r for r in result["resultados"] if r["cuenta"]["codigo"] == "1101")
    assert caja["final_deudor"] == Decimal("800")


def test_balance_sin_fechas(db, setup):
    # Sin fechas, toma todo el histórico
    _asiento(db, setup, fecha=datetime(2025, 1, 1, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="100")
    _asiento(db, setup, fecha=datetime(2026, 3, 1, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="200")

    result = get_balance_comprobacion(db)
    assert result["totales"]["inicial_deudor"] == Decimal("0")
    assert result["totales"]["debe"] == Decimal("300")
    assert result["cuadrado_final"] is True