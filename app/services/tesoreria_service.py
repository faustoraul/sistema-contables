from bson import ObjectId
from datetime import datetime, timezone
from bson.decimal128 import Decimal128

class TesoreriaError(Exception):
    pass

def registrar_cobro_caja(db, *, monto, referencia, session=None):
    """Registra una entrada de efectivo en Caja (1101)."""
    if monto <= 0:
        raise TesoreriaError("El monto debe ser mayor a cero")
    
    # En un sistema completo, esto crearía un documento en 'movimientos_caja'.
    # Para esta fase, el flujo de efectivo se refleja directamente en el asiento contable
    # y en el arqueo que haremos en la Fase 20.
    pass