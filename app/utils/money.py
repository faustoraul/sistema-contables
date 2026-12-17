"""Utilidades monetarias: Decimal, Decimal128, cuantización bancaria y formato DOP."""

from decimal import Decimal, ROUND_HALF_EVEN, InvalidOperation

from bson import Decimal128


CENTAVOS = Decimal("0.01")


def to_decimal(value) -> Decimal:
    """Convierte int, float, str o Decimal a Decimal sin perder precisión.

    Los floats se convierten vía str() para evitar arrastrar la representación
    binaria (0.1 + 0.2). Los Decimal128 se convierten por su repr decimal.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, Decimal128):
        return value.to_decimal()
    if isinstance(value, bool):
        raise ValueError("Los booleanos no son importes válidos")
    if isinstance(value, (int, str)):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    raise TypeError(f"Tipo de importe no soportado: {type(value)!r}")


def quantize_2(value) -> Decimal:
    """Redondea a 2 decimales con ROUND_HALF_EVEN (bancario)."""
    try:
        return to_decimal(value).quantize(CENTAVOS, rounding=ROUND_HALF_EVEN)
    except InvalidOperation as exc:
        raise ValueError(f"Importe inválido: {value!r}") from exc


def to_decimal128(value) -> Decimal128:
    """Convierte a Decimal128 redondeado a 2 decimales."""
    return Decimal128(quantize_2(value))


def from_decimal128(value) -> Decimal:
    """Devuelve un Decimal a partir de un Decimal128 (o del valor dado)."""
    return quantize_2(value)


def format_dop(value) -> str:
    """Formatea un importe como 'RD$ 1,234.56'."""
    d = quantize_2(value)
    signo = "-" if d < 0 else ""
    entero, _, fraccion = f"{abs(d):.2f}".partition(".")
    miles = f"{int(entero):,}".replace(",", ",")
    return f"{signo}RD$ {miles}.{fraccion}"