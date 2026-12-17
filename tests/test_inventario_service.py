from decimal import Decimal
import pytest
from bson import ObjectId

from app.services import inventario_service, productos_service, categorias_service

@pytest.fixture()
def prod_id(db):
    cid = categorias_service.create_categoria(db, nombre="Cat1", impuesto_id=ObjectId())
    pid = productos_service.create_producto(
        db, sku="P001", nombre="Prod1", categoria_id=cid,
        precio_venta=Decimal("10"), existencia=Decimal("0"), costo=Decimal("0"), minimo=Decimal("0")
    )
    return pid

def test_entrada_calcula_promedio(db, prod_id):
    # Entrada 1: 10 unidades a $100 -> prom = 100
    inventario_service.registrar_movimiento(
        db, producto_id=prod_id, tipo="entrada", cantidad=Decimal("10"), costo_unitario=Decimal("100"), user_id=ObjectId()
    )
    p = db.productos.find_one({"_id": prod_id})
    assert p["existencia"].to_decimal() == Decimal("10.00")
    assert p["costo_actual"].to_decimal() == Decimal("100.0000")

    # Entrada 2: 10 unidades a $200 -> prom = (1000 + 2000) / 20 = 150
    inventario_service.registrar_movimiento(
        db, producto_id=prod_id, tipo="entrada", cantidad=Decimal("10"), costo_unitario=Decimal("200"), user_id=ObjectId()
    )
    p = db.productos.find_one({"_id": prod_id})
    assert p["existencia"].to_decimal() == Decimal("20.00")
    assert p["costo_actual"].to_decimal() == Decimal("150.0000")

def test_salida_usa_promedio(db, prod_id):
    # Entrada inicial
    inventario_service.registrar_movimiento(
        db, producto_id=prod_id, tipo="entrada", cantidad=Decimal("10"), costo_unitario=Decimal("100"), user_id=ObjectId()
    )
    # Salida 4
    inventario_service.registrar_movimiento(
        db, producto_id=prod_id, tipo="salida", cantidad=Decimal("4"), user_id=ObjectId()
    )
    p = db.productos.find_one({"_id": prod_id})
    assert p["existencia"].to_decimal() == Decimal("6.00")
    assert p["costo_actual"].to_decimal() == Decimal("100.0000")

    # Verificar Kardex
    k = list(db.kardex.find({"producto_id": prod_id}))
    assert len(k) == 2
    # Salida (última)
    salida = k[1]
    assert salida["cantidad"].to_decimal() == Decimal("4.00")
    assert salida["costo_unitario"].to_decimal() == Decimal("100.0000")
    assert salida["costo_total"].to_decimal() == Decimal("400.00")

def test_stock_insuficiente(db, prod_id):
    with pytest.raises(inventario_service.InventarioError):
        inventario_service.registrar_movimiento(
            db, producto_id=prod_id, tipo="salida", cantidad=Decimal("5"), user_id=ObjectId()
        )