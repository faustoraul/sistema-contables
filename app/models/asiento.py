"""Estructura del documento de asiento contable."""

from datetime import datetime, timezone

TIPOS_ASIENTO = (
    "manual", "apertura", "factura", "compra", "pago", "cobro",
    "ajuste", "cierre", "reversion",
)

ESTADOS_ASIENTO = ("confirmado", "revertido")


def make_asiento_document(
    *,
    numero: str,
    fecha,
    descripcion: str,
    referencia: str,
    tipo: str,
    lineas: list[dict],
    total_debe,
    total_haber,
    periodo_id,
    user_id,
    idempotency_key: str | None = None,
    origen: dict | None = None,
    reversal_of=None,
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "numero": numero,
        "fecha": fecha,
        "descripcion": descripcion,
        "referencia": referencia or "",
        "tipo": tipo,
        "origen": origen,
        "estado": "confirmado",
        "lineas": lineas,
        "total_debe": total_debe,
        "total_haber": total_haber,
        "idempotency_key": idempotency_key,
        "periodo_id": periodo_id,
        "created_at": now,
        "created_by": user_id,
        "confirmed_at": now,
        "confirmed_by": user_id,
        "reversal_of": reversal_of,
        "reversed_by": None,
    }