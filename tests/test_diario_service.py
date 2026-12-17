from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.services import asientos_service
from app.services.cuentas_service import create_cuenta
from app.services.diario_service import DiarioError, build_filtro, get_diario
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
    return uid


def _asiento(db, uid, *, fecha, debe_cuenta, haber_cuenta, monto, ref=""):
    return asientos_service.create_asiento(
        db,
        db.client,
        fecha=fecha,
        descripcion=f"Asiento {ref}",
        referencia=ref,
        lineas=[
            {"cuenta_codigo": debe_cuenta, "debe": Decimal(monto), "haber": Decimal("0")},
            {"cuenta_codigo": haber_cuenta, "debe": Decimal("0"), "haber": Decimal(monto)},
        ],
        user_id=uid,
    )


def test_empty_diario(db, setup):
    result = get_diario(db)
    assert result["movimientos"] == []
    assert result["total_debe"] == Decimal("0")
    assert result["total_haber"] == Decimal("0")
    assert result["cuadrado"] is True


def test_diario_lists_all_lines(db, setup):
    _asiento(db, setup, fecha=datetime(2026, 3, 1, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="100", ref="V1")
    _asiento(db, setup, fecha=datetime(2026, 3, 2, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="250", ref="V2")
    result = get_diario(db)
    assert len(result["movimientos"]) == 4  # 2 asientos × 2 líneas
    assert result["total_debe"] == Decimal("350")
    assert result["total_haber"] == Decimal("350")
    assert result["cuadrado"] is True


def test_diario_chronological_order(db, setup):
    _asiento(db, setup, fecha=datetime(2026, 3, 5, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="100", ref="V2")
    _asiento(db, setup, fecha=datetime(2026, 3, 1, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="50", ref="V1")
    result = get_diario(db)
    fechas = [m["fecha"] for m in result["movimientos"]]
    assert fechas == sorted(fechas)


def test_filter_by_date_range(db, setup):
    _asiento(db, setup, fecha=datetime(2026, 3, 1, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="100", ref="V1")
    _asiento(db, setup, fecha=datetime(2026, 3, 20, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="200", ref="V2")
    result = get_diario(db, desde="2026-03-10", hasta="2026-03-31")
    assert len(result["movimientos"]) == 2
    assert all(m["referencia"] == "V2" for m in result["movimientos"])


def test_filter_by_cuenta(db, setup):
    _asiento(db, setup, fecha=datetime(2026, 3, 1, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="100", ref="V1")
    result = get_diario(db, cuenta_codigo="1101")
    assert len(result["movimientos"]) == 1
    assert result["movimientos"][0]["cuenta_codigo"] == "1101"
    assert result["total_debe"] == Decimal("100")
    assert result["total_haber"] == Decimal("0")


def test_filter_by_referencia(db, setup):
    _asiento(db, setup, fecha=datetime(2026, 3, 1, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="100", ref="FAC-001")
    _asiento(db, setup, fecha=datetime(2026, 3, 2, tzinfo=timezone.utc),
             debe_cuenta="1101", haber_cuenta="41", monto="50", ref="COMP-001")
    result = get_diario(db, referencia="fac")
    assert len(result["movimientos"]) == 2
    assert all("FAC" in m["referencia"] for m in result["movimientos"])


def test_filter_by_estado(db, setup):
    a = _asiento(db, setup, fecha=datetime(2026, 3, 1, tzinfo=timezone.utc),
                 debe_cuenta="1101", haber_cuenta="41", monto="100", ref="V1")
    asientos_service.reverse_asiento(
        db, db.client, a["_id"], user_id=setup, motivo="test"
    )
    rev = get_diario(db, estado="revertido")
    assert len(rev["movimientos"]) == 2
    assert all(m["estado"] == "revertido" for m in rev["movimientos"])


def test_invalid_date_raises(db):
    with pytest.raises(DiarioError):
        get_diario(db, desde="not-a-date")


def test_build_filtro_pure(db):
    filtro = build_filtro(desde="2026-03-01", hasta="2026-03-31",
                          cuenta_codigo="1101", estado="confirmado")
    assert "fecha" in filtro
    assert filtro["fecha"]["$gte"] == datetime(2026, 3, 1, 0, 0)
    assert filtro["fecha"]["$lte"] == datetime(2026, 3, 31, 0, 0)
    assert filtro["lineas.cuenta_codigo"] == "1101"
    assert filtro["estado"] == "confirmado"


def test_truncado_flag(db, setup):
    for i in range(3):
        _asiento(db, setup, fecha=datetime(2026, 3, i + 1, tzinfo=timezone.utc),
                 debe_cuenta="1101", haber_cuenta="41", monto="10", ref=f"V{i}")
    result = get_diario(db, limit=2)
    assert result["truncado"] is True