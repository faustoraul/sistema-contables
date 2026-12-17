import pytest
from bson import ObjectId
from app.services.proveedores_service import (
    ProveedorServiceError, create_proveedor, get_proveedor_by_id, listar_proveedores, toggle_proveedor, update_proveedor
)

@pytest.fixture()
def user_id():
    return ObjectId()

def test_create_proveedor(db, user_id):
    pid = create_proveedor(db, nombre="Distribuidora ABC", identificacion="131-12345-6", email="ventas@abc.com", user_id=user_id)
    p = db.proveedores.find_one({"_id": pid})
    assert p["nombre"] == "Distribuidora ABC"
    assert p["saldo_actual"].to_decimal() == 0

def test_duplicate_identificacion(db, user_id):
    create_proveedor(db, nombre="A", identificacion="123", user_id=user_id)
    with pytest.raises(ProveedorServiceError):
        create_proveedor(db, nombre="B", identificacion="123", user_id=user_id)

def test_empty_identificacion_allowed(db, user_id):
    create_proveedor(db, nombre="A", identificacion="", user_id=user_id)
    create_proveedor(db, nombre="B", identificacion="", user_id=user_id)
    assert db.proveedores.count_documents({}) == 2

def test_toggle_y_editar(db, user_id):
    pid = create_proveedor(db, nombre="A", user_id=user_id)
    toggle_proveedor(db, pid)
    assert get_proveedor_by_id(db, pid)["activo"] is False
    update_proveedor(db, pid, nombre="B", telefono="809-123-4567")
    assert get_proveedor_by_id(db, pid)["nombre"] == "B"

def test_listar_y_buscar(db, user_id):
    create_proveedor(db, nombre="Zacarias", identificacion="Z-1", user_id=user_id)
    create_proveedor(db, nombre="Maria", identificacion="M-1", user_id=user_id)
    res = listar_proveedores(db, q="zac")
    assert len(res) == 1