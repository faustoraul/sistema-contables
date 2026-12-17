import pytest

from app.services.empresa_service import (
    EmpresaServiceError,
    get_empresa,
    save_empresa,
)


def test_create_and_update_singleton(db):
    save_empresa(
        db,
        nombre="Demo SRL",
        rnc="131880681",
        direccion="Calle 1",
        telefono="809-000-0000",
        email="info@demo.do",
    )
    save_empresa(
        db,
        nombre="Demo SRL 2",
        rnc="131880681",
        direccion="Calle 2",
        telefono="809-000-0001",
        email="info2@demo.do",
    )
    assert db.empresa.count_documents({}) == 1
    assert get_empresa(db)["nombre"] == "Demo SRL 2"


def test_invalid_rnc(db):
    with pytest.raises(EmpresaServiceError):
        save_empresa(
            db,
            nombre="X",
            rnc="000000000",
            direccion="",
            telefono="",
            email="a@a.co",
        )