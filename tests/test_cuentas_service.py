import pytest

from app.services.cuentas_service import (
    CuentaServiceError,
    create_cuenta,
    get_by_codigo,
    listar_cuentas,
    toggle_cuenta,
    update_cuenta,
)


def _base_plan(db):
    create_cuenta(db, codigo="1", nombre="Activo", tipo="activo")
    create_cuenta(
        db, codigo="11", nombre="Activo Corriente", tipo="activo", padre_codigo="1"
    )


def test_create_root_cuenta(db):
    create_cuenta(db, codigo="1", nombre="Activo", tipo="activo")
    doc = get_by_codigo(db, "1")
    assert doc["nivel"] == 1
    assert doc["padre_id"] is None
    assert doc["naturaleza"] == "deudora"  # default para activo


def test_create_hija_hereda_tipo_y_nivel(db):
    _base_plan(db)
    create_cuenta(
        db, codigo="1101", nombre="Caja", tipo="activo", padre_codigo="11"
    )
    doc = get_by_codigo(db, "1101")
    assert doc["nivel"] == 3
    assert doc["naturaleza"] == "deudora"


def test_create_contra_cuenta_naturaleza_manual(db):
    create_cuenta(db, codigo="4", nombre="Ingresos", tipo="ingreso")
    create_cuenta(
        db, codigo="41", nombre="Ing. Oper.", tipo="ingreso", padre_codigo="4"
    )
    create_cuenta(
        db,
        codigo="4102",
        nombre="Devoluciones",
        tipo="ingreso",
        padre_codigo="41",
        naturaleza="deudora",
    )
    doc = get_by_codigo(db, "4102")
    assert doc["naturaleza"] == "deudora"


def test_reject_non_numeric_code(db):
    with pytest.raises(CuentaServiceError):
        create_cuenta(db, codigo="A1", nombre="X", tipo="activo")


def test_reject_duplicate_code(db):
    create_cuenta(db, codigo="1", nombre="Activo", tipo="activo")
    with pytest.raises(CuentaServiceError):
        create_cuenta(db, codigo="1", nombre="Otra", tipo="activo")


def test_reject_parent_missing(db):
    with pytest.raises(CuentaServiceError):
        create_cuenta(
            db, codigo="11", nombre="X", tipo="activo", padre_codigo="9"
        )


def test_reject_type_mismatch(db):
    create_cuenta(db, codigo="1", nombre="Activo", tipo="activo")
    with pytest.raises(CuentaServiceError):
        create_cuenta(
            db, codigo="11", nombre="X", tipo="pasivo", padre_codigo="1"
        )


def test_reject_code_not_prefix(db):
    create_cuenta(db, codigo="1", nombre="Activo", tipo="activo")
    with pytest.raises(CuentaServiceError):
        create_cuenta(
            db, codigo="21", nombre="X", tipo="activo", padre_codigo="1"
        )


def test_toggle_with_children_active_blocked(db):
    _base_plan(db)
    with pytest.raises(CuentaServiceError):
        toggle_cuenta(db, "1")  # tiene hija activa


def test_toggle_ok_after_children_deactivated(db):
    _base_plan(db)
    toggle_cuenta(db, "11")  # desactiva hija
    toggle_cuenta(db, "1")   # ahora se puede desactivar padre
    assert get_by_codigo(db, "1")["activa"] is False


def test_update_naturaleza(db):
    create_cuenta(db, codigo="1", nombre="Activo", tipo="activo")
    update_cuenta(db, "1", naturaleza="acreedora")
    assert get_by_codigo(db, "1")["naturaleza"] == "acreedora"


def test_listar_filtros(db):
    create_cuenta(db, codigo="1", nombre="Activo", tipo="activo")
    create_cuenta(db, codigo="2", nombre="Pasivo", tipo="pasivo")
    create_cuenta(db, codigo="3", nombre="Patrimonio", tipo="patrimonio")
    toggle_cuenta(db, "3")  # desactiva patrimonio

    assert len(listar_cuentas(db)) == 3
    assert len(listar_cuentas(db, tipo="activo")) == 1
    assert len(listar_cuentas(db, estado="activas")) == 2
    assert len(listar_cuentas(db, q="Activo")) == 1