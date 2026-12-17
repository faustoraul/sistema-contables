from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.services import asientos_service
from app.services.cuentas_service import create_cuenta, toggle_cuenta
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


def test_create_simple_asiento(db, setup):
    fecha = datetime(2026, 3, 15, tzinfo=timezone.utc)
    a = asientos_service.create_asiento(
        db, db.client,
        fecha=fecha,
        descripcion="Venta demo",
        lineas=[
            {"cuenta_codigo": "1101", "descripcion": "Caja",
             "debe": Decimal("100"), "haber": Decimal("0")},
            {"cuenta_codigo": "41", "descripcion": "Venta",
             "debe": Decimal("0"), "haber": Decimal("100")},
        ],
        user_id=setup,
    )
    assert a["numero"].startswith("AS-2026-")
    assert a["estado"] == "confirmado"
    assert a["total_debe"] == a["total_haber"]


def test_reject_unbalanced(db, setup):
    with pytest.raises(asientos_service.AsientoError):
        asientos_service.create_asiento(
            db, db.client,
            fecha=datetime(2026, 3, 15, tzinfo=timezone.utc),
            descripcion="X",
            lineas=[
                {"cuenta_codigo": "1101", "debe": Decimal("100"),
                 "haber": Decimal("0")},
                {"cuenta_codigo": "41", "debe": Decimal("0"),
                 "haber": Decimal("50")},
            ],
            user_id=setup,
        )


def test_reject_empty(db, setup):
    with pytest.raises(asientos_service.AsientoError):
        asientos_service.create_asiento(
            db, db.client,
            fecha=datetime(2026, 3, 15, tzinfo=timezone.utc),
            descripcion="X",
            lineas=[
                {"cuenta_codigo": "1101", "debe": Decimal("0"),
                 "haber": Decimal("0")},
            ],
            user_id=setup,
        )


def test_reject_unknown_cuenta(db, setup):
    with pytest.raises(asientos_service.AsientoError):
        asientos_service.create_asiento(
            db, db.client,
            fecha=datetime(2026, 3, 15, tzinfo=timezone.utc),
            descripcion="X",
            lineas=[
                {"cuenta_codigo": "9999", "debe": Decimal("100"),
                 "haber": Decimal("0")},
                {"cuenta_codigo": "41", "debe": Decimal("0"),
                 "haber": Decimal("100")},
            ],
            user_id=setup,
        )


def test_reject_inactive_cuenta(db, setup):
    toggle_cuenta(db, "1101")
    with pytest.raises(asientos_service.AsientoError):
        asientos_service.create_asiento(
            db, db.client,
            fecha=datetime(2026, 3, 15, tzinfo=timezone.utc),
            descripcion="X",
            lineas=[
                {"cuenta_codigo": "1101", "debe": Decimal("100"),
                 "haber": Decimal("0")},
                {"cuenta_codigo": "41", "debe": Decimal("0"),
                 "haber": Decimal("100")},
            ],
            user_id=setup,
        )


def test_idempotency(db, setup):
    fecha = datetime(2026, 3, 15, tzinfo=timezone.utc)
    lineas = [
        {"cuenta_codigo": "1101", "debe": Decimal("100"), "haber": Decimal("0")},
        {"cuenta_codigo": "41", "debe": Decimal("0"), "haber": Decimal("100")},
    ]
    a1 = asientos_service.create_asiento(
        db, db.client, fecha=fecha, descripcion="X",
        lineas=lineas, user_id=setup, idempotency_key="test-1",
    )
    a2 = asientos_service.create_asiento(
        db, db.client, fecha=fecha, descripcion="X",
        lineas=lineas, user_id=setup, idempotency_key="test-1",
    )
    assert a1["_id"] == a2["_id"]
    assert db.asientos.count_documents({}) == 1


def test_reverse_asiento(db, setup):
    a = asientos_service.create_asiento(
        db, db.client,
        fecha=datetime(2026, 3, 15, tzinfo=timezone.utc),
        descripcion="Venta",
        lineas=[
            {"cuenta_codigo": "1101", "debe": Decimal("100"),
             "haber": Decimal("0")},
            {"cuenta_codigo": "41", "debe": Decimal("0"),
             "haber": Decimal("100")},
        ],
        user_id=setup,
    )
    r = asientos_service.reverse_asiento(
        db, db.client, a["_id"], user_id=setup, motivo="Corrección",
    )
    assert r["tipo"] == "reversion"
    assert r["reversal_of"] == a["_id"]
    original = db.asientos.find_one({"_id": a["_id"]})
    assert original["estado"] == "revertido"
    assert original["reversed_by"] == r["_id"]


def test_cannot_reverse_twice(db, setup):
    a = asientos_service.create_asiento(
        db, db.client,
        fecha=datetime(2026, 3, 15, tzinfo=timezone.utc),
        descripcion="Venta",
        lineas=[
            {"cuenta_codigo": "1101", "debe": Decimal("100"),
             "haber": Decimal("0")},
            {"cuenta_codigo": "41", "debe": Decimal("0"),
             "haber": Decimal("100")},
        ],
        user_id=setup,
    )
    asientos_service.reverse_asiento(
        db, db.client, a["_id"], user_id=setup, motivo="ok",
    )
    with pytest.raises(asientos_service.AsientoError):
        asientos_service.reverse_asiento(
            db, db.client, a["_id"], user_id=setup, motivo="ok",
        )