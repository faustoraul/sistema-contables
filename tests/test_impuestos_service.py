from decimal import Decimal

import pytest

from app.services.impuestos_service import (
    ImpuestoServiceError,
    create_impuesto,
    list_impuestos,
    toggle_impuesto,
)


def test_create_and_list(db):
    create_impuesto(db, codigo="ITBIS18", nombre="ITBIS 18%", tasa=Decimal("0.18"))
    create_impuesto(db, codigo="EXENTO", nombre="Exento", tasa=Decimal("0"))
    assert len(list_impuestos(db)) == 2


def test_duplicate_code(db):
    create_impuesto(db, codigo="ITBIS18", nombre="ITBIS 18%", tasa=Decimal("0.18"))
    with pytest.raises(ImpuestoServiceError):
        create_impuesto(db, codigo="ITBIS18", nombre="Otro", tasa=Decimal("0.18"))


def test_invalid_tasa(db):
    with pytest.raises(ImpuestoServiceError):
        create_impuesto(db, codigo="X", nombre="X", tasa=Decimal("1.5"))


def test_toggle(db):
    iid = create_impuesto(db, codigo="TST", nombre="Test", tasa=Decimal("0.18"))
    toggle_impuesto(db, iid)
    doc = db.impuestos.find_one({"_id": iid})
    assert doc["activo"] is False