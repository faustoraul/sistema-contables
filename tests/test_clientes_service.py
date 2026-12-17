from decimal import Decimal
import pytest

from app.services.clientes_service import (
    ClienteServiceError,
    create_cliente,
    get_cliente_by_id,
    listar_clientes,
    toggle_cliente,
    update_cliente,
)


@pytest.fixture()
def user_id(db):
    from bson import ObjectId
    return ObjectId()


def test_create_cliente(db, user_id):
    cid = create_cliente(
        db,
        nombre="Juan Pérez",
        identificacion="001-1234567-8",
        limite_credito=Decimal("5000.00"),
        dias_credito=30,
        user_id=user_id,
    )
    c = db.clientes.find_one({"_id": cid})
    assert c["nombre"] == "Juan Pérez"
    assert c["limite_credito"].to_decimal() == Decimal("5000.00")
    assert c["saldo_actual"].to_decimal() == Decimal("0.00")
    assert c["activo"] is True


def test_duplicate_identificacion(db, user_id):
    create_cliente(db, nombre="A", identificacion="123", user_id=user_id)
    with pytest.raises(ClienteServiceError):
        create_cliente(db, nombre="B", identificacion="123", user_id=user_id)


def test_empty_identificacion_allowed(db, user_id):
    create_cliente(db, nombre="A", identificacion="", user_id=user_id)
    create_cliente(db, nombre="B", identificacion="", user_id=user_id)
    assert db.clientes.count_documents({}) == 2


def test_negativo_limite(db, user_id):
    with pytest.raises(ClienteServiceError):
        create_cliente(db, nombre="A", limite_credito=-1, user_id=user_id)


def test_toggle_y_editar(db, user_id):
    cid = create_cliente(db, nombre="A", user_id=user_id)
    toggle_cliente(db, cid)
    assert get_cliente_by_id(db, cid)["activo"] is False

    update_cliente(
        db, cid, nombre="B", limite_credito=Decimal("1000"), dias_credito=15
    )
    c = get_cliente_by_id(db, cid)
    assert c["nombre"] == "B"
    assert c["limite_credito"].to_decimal() == Decimal("1000.00")
    assert c["dias_credito"] == 15


def test_listar_y_buscar(db, user_id):
    create_cliente(db, nombre="Zacarias", identificacion="Z-1", user_id=user_id)
    create_cliente(db, nombre="Maria", identificacion="M-1", user_id=user_id)
    
    res = listar_clientes(db, q="zac")
    assert len(res) == 1
    assert res[0]["nombre"] == "Zacarias"

    res_id = listar_clientes(db, q="M-1")
    assert len(res_id) == 1
    assert res_id[0]["nombre"] == "Maria"