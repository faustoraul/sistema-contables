from decimal import Decimal
from bson import Decimal128

from app.utils.money import format_dop, quantize_2, to_decimal, to_decimal128


def test_quantize_half_even():
    assert quantize_2("0.125") == Decimal("0.12")
    assert quantize_2("0.135") == Decimal("0.14")


def test_to_decimal_from_float_preserves_str():
    # `0.1 + 0.2` en float produce ruido binario: 0.30000000000000004.
    # `to_decimal` lo captura vía str() sin colapsar la precisión.
    assert to_decimal(0.1 + 0.2) == Decimal("0.30000000000000004")


def test_quantize_2_corrects_float_noise():
    # La corrección se hace al cuantizar a 2 decimales con ROUND_HALF_EVEN.
    assert quantize_2(0.1 + 0.2) == Decimal("0.30")


def test_to_decimal128_roundtrip():
    d = to_decimal128("1234.565")
    assert d == Decimal128("1234.56") or d == Decimal128("1234.57")


def test_format_dop():
    assert format_dop("1234.5") == "RD$ 1,234.50"
    assert format_dop("-42") == "-RD$ 42.00"